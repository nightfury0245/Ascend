"""Quests: creation, editing, lifecycle and the completion transaction."""
from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.timeutil import local_date, utcnow
from app.db import models as m
from app.domain import feedback as fbk
from app.domain import lifecycle as lc
from app.domain import progression as pg
from app.domain.catalogue import ATTRIBUTES
from app.domain.enums import (AttributeKey, Blocker, Feel, HelpLevel, QuestKind, QuestOutcome, QuestStatus, SkillState)
from app.services import progression as prog
from app.services.common import check_version, emit, log_decision, owned

EDITABLE = {"planned", "paused"}
HOST_CATEGORIES = {"exercise", "relationship", "other"}


def quest_dict(q: m.Quest, skill_name: str | None = None, goal_title: str | None = None) -> dict:
    return {"id": str(q.id), "kind": q.kind, "is_trial": q.is_trial, "title": q.title, "description": q.description,
            "expected_outcome": q.expected_outcome, "completion_criteria": q.completion_criteria,
            "attribute": q.attribute, "skill_id": str(q.skill_id) if q.skill_id else None, "skill_name": skill_name,
            "goal_id": str(q.goal_id) if q.goal_id else None, "goal_title": goal_title,
            "milestone_id": str(q.milestone_id) if q.milestone_id else None,
            "difficulty": q.difficulty, "estimated_minutes": q.estimated_minutes, "minimum_minutes": q.minimum_minutes,
            "priority": q.priority, "status": q.status, "outcome": q.outcome,
            "scheduled_date": q.scheduled_date.isoformat() if q.scheduled_date else None,
            "original_date": q.original_date.isoformat() if q.original_date else None,
            "reschedule_count": q.reschedule_count, "deadline": q.deadline.isoformat() if q.deadline else None,
            "host_category": q.host_category, "source": q.source, "xp_awarded": q.xp_awarded,
            "started_at": q.started_at.isoformat() if q.started_at else None,
            "resumed_at": q.resumed_at.isoformat() if q.resumed_at else None, "active_seconds": q.active_seconds,
            "completed_at": q.completed_at.isoformat() if q.completed_at else None,
            "skip_reason": q.skip_reason, "created_at": q.created_at.isoformat() if q.created_at else None,
            "version": q.version}


def view(db: Session, q: m.Quest) -> dict:
    sk = db.get(m.Skill, q.skill_id) if q.skill_id else None
    g = db.get(m.Goal, q.goal_id) if q.goal_id else None
    return quest_dict(q, sk.name if sk else None, g.title if g else None)


def _validate_links(db: Session, player: m.Player, data: dict, attribute: str) -> tuple[m.Skill | None, m.Goal | None]:
    skill = goal = None
    if data.get("skill_id"):
        skill = owned(db, m.Skill, data["skill_id"], player.id, "Skill")
        if skill.attribute != attribute:
            raise ApiError(400, "invalid_skill", "That skill belongs to a different attribute.")
        if skill.pattern_only:
            raise ApiError(400, "pattern_only",
                           f"{skill.name} grows from patterns in how you play (consistency, coming back), not from quests.")
        if skill.archived_at is not None:
            raise ApiError(400, "invalid_skill", "That skill is archived.")
    if data.get("goal_id"):
        goal = owned(db, m.Goal, data["goal_id"], player.id, "Main quest")
        if goal.status not in ("active", "draft"):
            raise ApiError(400, "goal_inactive", "That main quest isn't active.")
    if data.get("milestone_id"):
        ms = owned(db, m.Milestone, data["milestone_id"], player.id, "Milestone")
        if goal is None or ms.goal_id != goal.id:
            raise ApiError(400, "invalid_milestone", "That milestone belongs to a different main quest.")
    return skill, goal


def create(db: Session, player: m.Player, data: dict) -> dict:
    attribute = data["attribute"]
    if attribute not in {a.value for a in AttributeKey}:
        raise ApiError(400, "invalid_attribute", "Unknown attribute.")
    skill, goal = _validate_links(db, player, data, attribute)
    est, minimum = data["estimated_minutes"], data.get("minimum_minutes") or max(5, data["estimated_minutes"] // 2)
    if minimum > est:
        raise ApiError(400, "invalid_minutes", "The minimum version can't be longer than the full quest.")
    today = local_date(player.timezone)
    if data.get("scheduled_date") and data["scheduled_date"] < today:
        raise ApiError(400, "invalid_date", "A quest can't be scheduled in the past.")
    host = data.get("host_category")
    if host is not None:
        allowed = {c.value for c in ATTRIBUTES[AttributeKey(attribute)].hostable_in}
        if host not in allowed:
            raise ApiError(400, "invalid_host", f"{ATTRIBUTES[AttributeKey(attribute)].name} quests can't run inside {host} time.")
    if data.get("is_trial") and data["kind"] != "challenge":
        raise ApiError(400, "invalid_trial", "Trials are challenge quests.")
    q = m.Quest(player_id=player.id, kind=data["kind"], is_trial=bool(data.get("is_trial")), title=data["title"].strip()[:160],
                description=data.get("description"), expected_outcome=data.get("expected_outcome"),
                completion_criteria=[c.strip() for c in data.get("completion_criteria", []) if c.strip()][:10],
                attribute=attribute, skill_id=skill.id if skill else None, goal_id=goal.id if goal else None,
                milestone_id=data.get("milestone_id"), difficulty=data.get("difficulty") or (skill.current_difficulty if skill else 2),
                estimated_minutes=est, minimum_minutes=minimum, priority=data.get("priority", "medium"),
                scheduled_date=data.get("scheduled_date"), deadline=data.get("deadline"), host_category=host,
                source=data.get("source", "user"))
    if not q.title:
        raise ApiError(400, "invalid_title", "Give the quest a title.")
    if skill is not None and skill.awakened_at is None:
        skill.awakened_at = utcnow()
    db.add(q)
    db.flush()
    emit(db, player.id, "quest.created", "quest", q.id)
    return view(db, q)


def update(db: Session, player: m.Player, quest_id: str, data: dict, if_match: str | None) -> dict:
    q = owned(db, m.Quest, quest_id, player.id, "Quest", lock=True)
    check_version(q.version, if_match)
    if q.status not in EDITABLE:
        raise ApiError(409, "not_editable", f"A quest that is {q.status.replace('_', ' ')} can't be edited.")
    merged = {"skill_id": data.get("skill_id", str(q.skill_id) if q.skill_id else None),
              "goal_id": data.get("goal_id", str(q.goal_id) if q.goal_id else None),
              "milestone_id": data.get("milestone_id", str(q.milestone_id) if q.milestone_id else None)}
    skill, goal = _validate_links(db, player, merged, q.attribute)
    for k in ("title", "description", "expected_outcome", "difficulty", "estimated_minutes", "minimum_minutes",
              "priority", "deadline", "host_category", "kind"):
        if k in data and data[k] is not None:
            setattr(q, k, data[k])
    if "completion_criteria" in data and data["completion_criteria"] is not None:
        q.completion_criteria = [c.strip() for c in data["completion_criteria"] if c.strip()][:10]
    if data.get("clear_deadline"):
        q.deadline = None
    q.skill_id, q.goal_id = (skill.id if skill else None), (goal.id if goal else None)
    if q.minimum_minutes > q.estimated_minutes:
        raise ApiError(400, "invalid_minutes", "The minimum version can't be longer than the full quest.")
    q.version += 1
    emit(db, player.id, "quest.updated", "quest", q.id)
    return view(db, q)


def list_quests(db: Session, player: m.Player, status: str | None, day: date | None, attribute: str | None,
                kind: str | None, goal_id: str | None, limit: int = 200) -> list[dict]:
    q = select(m.Quest).where(m.Quest.player_id == player.id)
    if status:
        q = q.where(m.Quest.status.in_(status.split(",")))
    if day:
        q = q.where(m.Quest.scheduled_date == day)
    if attribute:
        q = q.where(m.Quest.attribute == attribute)
    if kind:
        q = q.where(m.Quest.kind == kind)
    if goal_id:
        q = q.where(m.Quest.goal_id == uuid.UUID(goal_id))
    return [view(db, x) for x in db.scalars(q.order_by(m.Quest.created_at.desc()).limit(min(limit, 500)))]


# ---------------------------------------------------------------- lifecycle

def _state(q: m.Quest) -> lc.QuestState:
    return lc.QuestState(QuestStatus(q.status), q.scheduled_date, q.original_date, q.reschedule_count, q.started_at,
                         q.resumed_at, q.active_seconds, q.completed_at, QuestOutcome(q.outcome) if q.outcome else None,
                         q.skip_reason, q.cancel_reason, q.version)


def _apply(q: m.Quest, s: lc.QuestState) -> None:
    q.status, q.scheduled_date, q.original_date, q.reschedule_count = s.status.value, s.scheduled_date, s.original_date, s.reschedule_count
    q.started_at, q.resumed_at, q.active_seconds, q.completed_at = s.started_at, s.resumed_at, s.active_seconds, s.completed_at
    q.outcome = s.outcome.value if s.outcome else None
    q.skip_reason, q.cancel_reason, q.version = s.skip_reason, s.cancel_reason, s.version


def action(db: Session, player: m.Player, quest_id: str, name: str, if_match: str | None, **kw) -> dict:
    q = owned(db, m.Quest, quest_id, player.id, "Quest", lock=True)
    check_version(q.version, if_match)
    now, today = utcnow(), local_date(player.timezone)
    state = _state(q)
    if name == "start":
        t = lc.start(state, now)
    elif name == "pause":
        t = lc.pause(state, now)
    elif name == "skip":
        t = lc.skip(state, kw["reason"])
        log_decision(db, player.id, code="quest_skipped", source="user", attribute=q.attribute,
                     title=f"{q.title} skipped", change=f"Reason: {kw['reason']}",
                     expected="The planner lowers its weight next time" if "hard" in kw["reason"].lower() else
                     "It stays available without becoming backlog", ref_type="quest", ref_id=q.id)
    elif name == "reschedule":
        t = lc.reschedule(state, kw["new_date"], today, prog.configs()[1].reschedule_limit, kw.get("confirm", False))
        log_decision(db, player.id, code="quest_rescheduled", source="user", attribute=q.attribute,
                     title=f"{q.title} moved to {kw['new_date'].isoformat()}",
                     change=f"Moved {t.state.reschedule_count} time{'s' if t.state.reschedule_count != 1 else ''}",
                     ref_type="quest", ref_id=q.id)
    elif name == "cancel":
        t = lc.cancel(state, kw.get("reason"))
    else:
        raise ApiError(400, "invalid_action", "Unknown action.")
    _apply(q, t.state)
    emit(db, player.id, f"quest.{t.event}", "quest", q.id, {"status": q.status})
    return view(db, q)


# ---------------------------------------------------------------- completion

def complete(db: Session, player: m.Player, quest_id: str, data: dict, if_match: str | None) -> dict:
    """The authoritative completion transaction. All-or-nothing: any error rolls everything back."""
    q = owned(db, m.Quest, quest_id, player.id, "Quest", lock=True)   # serialises concurrent completions
    check_version(q.version, if_match)
    now, day = utcnow(), local_date(player.timezone)
    cfg = prog.prog_cfg()

    fb = fbk.validate_feedback(fbk.Feedback(
        outcome=QuestOutcome(data["outcome"]), actual_minutes=data["actual_minutes"], feel=Feel(data["feel"]),
        engagement=data["engagement"], blockers=tuple(Blocker(b) for b in data.get("blockers", [])),
        help=HelpLevel(data["help"]) if data.get("help") else None, learning=data.get("learning"),
        reflection=data.get("reflection")))
    was_started = q.started_at is not None
    t = lc.complete(_state(q), now, fb.outcome)
    _apply(q, t.state)

    db.add(m.QuestFeedback(quest_id=q.id, player_id=player.id, outcome=fb.outcome.value, actual_minutes=fb.actual_minutes,
                           feel=fb.feel.value, engagement=fb.engagement, help=fb.help.value if fb.help else None,
                           blockers=[b.value for b in fb.blockers], learning=fb.learning, reflection=fb.reflection,
                           local_date=day))

    skill = db.get(m.Skill, q.skill_id) if q.skill_id else None
    award = pg.quest_xp(pg.QuestAwardInput(
        quest_id=str(q.id), kind=QuestKind(q.kind), difficulty=q.difficulty, estimated_minutes=q.estimated_minutes,
        outcome=fb.outcome, was_started=was_started, help=fb.help if skill is not None else None,
        skill_verified_state=SkillState(skill.verified_state) if skill else SkillState.UNDISCOVERED,
        same_skill_completions_today=prog.same_skill_completions_on(db, player.id, skill.id, day) if skill else 0,
        xp_earned_today=prog.xp_earned_on(db, player.id, day)), cfg)
    prog.record_award(db, player.id, award, attribute=q.attribute, reason=q.title, at=now, day=day, quest_id=q.id,
                      skill_id=skill.id if skill else None)
    q.xp_awarded = award.amount

    evidence = None
    skill_changes: list[dict] = []
    adaptations: list[dict] = []
    if skill is not None:
        kind = "trial" if (q.is_trial and fb.outcome == QuestOutcome.CLEARED) else "quest"
        e = m.Evidence(player_id=player.id, skill_id=skill.id, kind=kind, quest_id=q.id, occurred_at=now, local_date=day,
                       outcome=fb.outcome.value, difficulty=q.difficulty, help=fb.help.value if fb.help else None,
                       verified=True, note=fb.learning, idempotency_key=f"quest:{q.id}")
        db.add(e)
        db.flush()
        evidence = {"skill": skill.name, "skill_id": str(skill.id), "kind": kind}
        skill_changes = prog.advance_skill(db, player, skill, now, day)
        adaptations = _adapt(db, player, q, skill, fb, now, day)

    bonuses = []
    if _daily_clear_reached(db, player, q, day):
        amount = prog.try_bonus(db, player.id, "daily_clear", day.isoformat(), attribute=None, at=now, day=day)
        if amount:
            bonuses.append({"kind": "daily_clear", "amount": amount})
            log_decision(db, player.id, code="daily_clear", source="progression",
                         title=f"Daily quest cleared on {day.isoformat()}", reasons=["Every core quest in today's plan is done"])
    attrs = {q.attribute} | ({skill.attribute} if skill else set())
    progress = prog.recompute(db, player, day, attrs)
    achievements = prog.check_achievements(db, player, now, day)
    emit(db, player.id, "quest.completed", "quest", q.id, {"outcome": fb.outcome.value, "xp": award.amount})
    return {"quest": view(db, q), "xp": {"amount": award.amount, "lines": [list(l) for l in award.lines]},
            "bonuses": bonuses, "evidence": evidence, "skill_changes": skill_changes, "progress": progress,
            "achievements": achievements, "adaptations": adaptations, "daily_clear": bool(bonuses)}


def _daily_clear_reached(db: Session, player: m.Player, q: m.Quest, day: date) -> bool:
    plan = db.scalars(select(m.DailyPlan).where(m.DailyPlan.player_id == player.id, m.DailyPlan.local_date == day)).first()
    if plan is None:
        return False
    core = [i.quest_id for i in plan.items if i.role == "core"]
    if not core or q.id not in core:
        return False
    rows = db.scalars(select(m.Quest).where(m.Quest.id.in_(core))).all()
    return all(r.status == "done" and r.outcome in ("cleared", "partial") for r in rows)


def _adapt(db: Session, player: m.Player, q: m.Quest, skill: m.Skill, fb: fbk.Feedback, now, day: date) -> list[dict]:
    prev_rows = db.execute(select(m.QuestFeedback).join(m.Quest, m.Quest.id == m.QuestFeedback.quest_id)
                           .where(m.Quest.skill_id == skill.id, m.QuestFeedback.quest_id != q.id)
                           .order_by(m.QuestFeedback.created_at.desc()).limit(5)).scalars().all()
    previous = [fbk.PastAttempt(QuestOutcome(r.outcome), Feel(r.feel), HelpLevel(r.help) if r.help else None, r.engagement)
                for r in reversed(prev_rows)]
    out = []
    skill.estimate_ratio = fbk.update_estimate_ratio(skill.estimate_ratio, fb.actual_minutes, q.estimated_minutes)
    skill.estimate_samples += 1
    for a in fbk.adaptations(fb, skill_name=skill.name, difficulty=q.difficulty, estimated_minutes=q.estimated_minutes,
                             previous_for_skill=previous):
        if "difficulty" in a.change:
            skill.current_difficulty = a.change["difficulty"]
        if "capacity_delta_minutes" in a.change:
            from datetime import timedelta
            player.capacity_delta_date = day + timedelta(days=1)
            player.capacity_delta_minutes = a.change["capacity_delta_minutes"]
        log_decision(db, player.id, code=a.code, source="feedback", attribute=q.attribute, title=a.message,
                     reasons=[f"From your debrief of “{q.title}”"], ref_type="skill", ref_id=skill.id, at=now)
        out.append({"code": a.code, "message": a.message})
    return out
