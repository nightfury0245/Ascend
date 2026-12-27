"""Foreground, requested support for the actual owned quest. Policy decisions never award XP."""
from dataclasses import asdict
from datetime import timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timeutil import local_date, utcnow
from app.db import models as m
from app.domain import jitai
from app.domain.behavior_design import support_trace
from app.services.common import owned
from app.services.returning import on_break


TRAINING = {"strength", "endurance", "mobility"}


def task_card(q: m.Quest, training: bool = False) -> jitai.TaskCard:
    """Keep the quest's mechanics and success condition; never substitute an unrelated skill exercise."""
    steps = tuple(s.strip() for s in (q.description or q.expected_outcome or q.title).splitlines() if s.strip())
    criterion = "; ".join(q.completion_criteria or []) or q.expected_outcome or q.title
    minutes = min(240, max(2, q.estimated_minutes))
    small = ("Work on just the first completion check:", (q.completion_criteria or [criterion])[0],
             "Save the part you actually finish. Mark cleared only if the full quest's criteria are met.")
    example = ("Use this quest's instructions:", *steps,
               f"Check your work against: {criterion}",
               "If a prerequisite is missing, stop and record that blocker rather than claiming a clear.")
    if "cv bullet" in q.title.lower():
        small = ("Rewrite only the action part of one CV bullet: a verb and the actual work you did. Save it.",
                 "Add its method and result later; record a partial clear if those are still missing.")
        example = ("Example only: ‘Answered support tickets’ becomes ‘Resolved 18 support tickets a day using a triage checklist.’",
                   "Rewrite your own bullet using a real action and result. Keep any number truthful; leave it out if unknown.",
                   f"Save it and check: {criterion}")
    elif "interview answer" in q.title.lower():
        small = ("Give a 30-second answer to ‘What did you contribute to a project?’",
                 "Save one improvement. Check which of the full quest's criteria you actually met.")
        example = ("Answer: ‘Tell me about a project you contributed to.’",
                   "Say what needed doing, your own action, and the actual result. A modest result is fine.",
                   "Write one sentence about what to tighten. Use your own experience, not an invented story.")
    elif "[2, 5, 8]" in (q.description or "") and "filter" in q.title.lower():
        small = ("Write the numbers [2, 5, 8] and the condition ‘greater than 6’ in your own notes.",
                 "Write which numbers pass that filter. Save your prediction; the full quest's other checks still apply.")
        example = ("A filter keeps only items matching its condition. With [2, 5, 8], ‘greater than 4’ keeps [5, 8].",
                   "Now change the condition to ‘greater than 6’ and save your prediction and a sentence explaining it.")
    elif all(word in (q.description or "") for word in ("employees", "Ana", "Bo", "Sales")):
        small = ("In your toy employee table, write which name matches department = 'Support'. Save that prediction.",
                 "Then return to the full quest to write its query. No live database is needed.")
        example = ("In the toy rows Ana/Sales and Bo/Support, a Sales filter keeps Ana and removes Bo.",
                   "Write SELECT name FROM employees WHERE department = 'Support'; and save the expected result.")
    alternate = ("Use this written checklist instead of the timer. Tick off only what you actually finish.",
                 *(q.completion_criteria or [criterion]))
    # No automatic intensity or difficulty increase. Stretch means a quality check on the same work.
    stretch = (*steps, "Use any remaining time to check the same work against its completion criteria.")
    if "[2, 5, 8]" in (q.description or "") and "filter" in q.title.lower():
        stretch = ("Complete the filter example, then add an item exactly equal to the threshold.",
                   "Predict whether that item passes ‘greater than’. Save why that boundary case matters.")
    return jitai.TaskCard(q.attribute, q.title, steps, small, example, alternate, stretch, criterion,
                          default_minutes=minutes, small_minutes=min(2, minutes), stretch_minutes=minutes, needs_routine=training)


def request(db: Session, player: m.Player, quest_id: str, body: dict) -> dict:
    q = owned(db, m.Quest, quest_id, player.id, "Quest", lock=True)
    db.scalar(select(m.Player.id).where(m.Player.id == player.id).with_for_update())
    now = utcnow()
    rows = db.scalars(select(m.QuestFeedback).join(m.Quest, m.Quest.id == m.QuestFeedback.quest_id).where(
        m.Quest.player_id == player.id,
        m.QuestFeedback.created_at >= now - timedelta(days=30),
        m.Quest.skill_id == q.skill_id if q.skill_id else m.Quest.attribute == q.attribute
    ).order_by(m.QuestFeedback.created_at.desc()).limit(5)).all()
    history = tuple(jitai.Attempt(r.outcome == "cleared", r.feel if r.feel_explicit else "unknown",
                                  r.engagement if r.engagement_explicit else None,
                                  r.feel_explicit or r.engagement_explicit) for r in reversed(rows))
    skill = db.get(m.Skill, q.skill_id) if q.skill_id else None
    card = task_card(q, q.attribute == "body" and (skill is None or skill.key.split(".")[0] in TRAINING))
    prior_support = db.scalars(select(m.SupportDecision).where(m.SupportDecision.player_id == player.id,
        m.SupportDecision.created_at >= now - timedelta(days=1),
        m.SupportDecision.context["context"]["trigger"].astext == "entry",
        m.SupportDecision.decision["action"].astext.notin_(("none", "continue"))).order_by(
        m.SupportDecision.created_at.desc())).all()
    today = local_date(player.timezone)
    prompts = prior_support
    latest_prompt = prompts[0] if prompts else None
    context = jitai.Context(task_id="current_quest", trigger=body["trigger"],
        available_minutes=min(body["available_minutes"], card.default_minutes) if body.get("budget_source") == "quest_estimate" else body["available_minutes"],
        energy="unknown",
        snoozed=body["trigger"] not in ("stuck", "smaller", "completed") and on_break(db, player),  # asking for help still works
        prompts_today=sum(s.created_at.astimezone(ZoneInfo(player.timezone)).date() == today for s in prompts),
        minutes_since_prompt=max(0, int((now - latest_prompt.created_at).total_seconds() // 60)) if latest_prompt else None,
        missing_prerequisite=bool(rows and "missing_prerequisite" in rows[0].blockers),
        task_done=q.status not in ("planned", "in_progress", "paused"),
        saved_routine_available=not card.needs_routine or q.source == "user", history=history)
    decision = jitai.decide(context, card)
    intervention = support_trace(decision.action, decision.steps)
    snapshot = {"context": asdict(context), "card": asdict(card), "quest_version": q.version,
                "observed_at": now.isoformat(), "source": "foreground_user_request",
                "budget_source": body.get("budget_source", "user_input"), "history_source": "owned_quest_feedback",
                "history_ids": [str(r.quest_id) for r in reversed(rows)],
                "history_observed_at": [r.created_at.isoformat() for r in reversed(rows)]}
    snapshot["intervention"] = intervention
    record = m.SupportDecision(player_id=player.id, quest_id=q.id, policy_version=decision.version,
                                context_hash=decision.context_hash, context=snapshot, decision=asdict(decision))
    db.add(record)
    db.flush()
    return {**asdict(decision), "occurrence_id": str(record.id), "observed_at": now.isoformat(),
            "budget_source": snapshot["budget_source"], "intervention": intervention, "awards_xp": False}


def history(db: Session, player: m.Player, quest_id: str) -> list[dict]:
    q = owned(db, m.Quest, quest_id, player.id, "Quest")
    return [{"occurrence_id": str(r.id), "observed_at": r.created_at.isoformat(),
             "context": r.context, "decision": r.decision} for r in db.scalars(select(m.SupportDecision).where(
                 m.SupportDecision.player_id == player.id, m.SupportDecision.quest_id == q.id
             ).order_by(m.SupportDecision.created_at.desc()).limit(50))]
