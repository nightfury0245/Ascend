"""Quests: creation, editing, lifecycle and the completion transaction."""
from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.timeutil import local_date, utcnow
from app.db import models as m
from app.domain import feedback as fbk
from app.domain import lifecycle as lc
from app.domain import progression as pg
from app.domain.catalogue import ATTRIBUTES, RETIRED_ACTIVATION_KEYS
from app.domain.errors import DuplicateAward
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
            "host_category": q.host_category, "source": q.source, "touches": q.touches, "in_library": q.in_library,
            "week_of": q.week_of.isoformat() if q.week_of else None, "template_key": q.template_key, "xp_awarded": q.xp_awarded,
            "started_at": q.started_at.isoformat() if q.started_at else None,
            "resumed_at": q.resumed_at.isoformat() if q.resumed_at else None, "active_seconds": q.active_seconds,
            "completed_at": q.completed_at.isoformat() if q.completed_at else None,
            "skip_reason": q.skip_reason, "created_at": q.created_at.isoformat() if q.created_at else None,
            "version": q.version}


def view(db: Session, q: m.Quest) -> dict:
    sk = db.get(m.Skill, q.skill_id) if q.skill_id else None
    g = db.get(m.Goal, q.goal_id) if q.goal_id else None
    fb = db.get(m.QuestFeedback, q.id) if q.status == "done" else None
    fix = db.scalars(select(m.XpLedger).where(m.XpLedger.quest_id == q.id, m.XpLedger.idempotency_key.like("reversal:%"))
                     ).first() if q.status == "done" and q.xp_awarded else None
    from app.services.return_paths import shaped_view
    return quest_dict(q, sk.name if sk else None, g.title if g else None) | {
        "shaped": shaped_view(db, q) if q.return_path_id else None,
        "actual_minutes": fb.actual_minutes if fb else None,
        "xp_correction": {"amount": fix.amount, "reason": fix.reason} if fix else None}


def _touches(lane: str | None, attribute: str) -> str | None:
    if lane is not None and lane == attribute:
        raise ApiError(400, "invalid_touch", "A quest already belongs to that lane. Choose a different one to touch.")
    return lane


def _validate_links(db: Session, player: m.Player, data: dict, attribute: str) -> tuple[m.Skill | None, m.Goal | None]:
    skill = goal = None
    if data.get("skill_id"):
        skill = owned(db, m.Skill, data["skill_id"], player.id, "Skill")
        if skill.attribute != attribute:
            raise ApiError(400, "invalid_skill", "That skill belongs to a different lane.")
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
    if data.get("in_library") and data.get("scheduled_date"):
        raise ApiError(400, "invalid_date", "A quest is either in the library or on a day.")
    if data.get("is_trial") and data["kind"] != "challenge":
        raise ApiError(400, "invalid_trial", "Trials are challenge quests.")
    q = m.Quest(player_id=player.id, kind=data["kind"], is_trial=bool(data.get("is_trial")), title=data["title"].strip()[:160],
                description=data.get("description"), expected_outcome=data.get("expected_outcome"),
                completion_criteria=[c.strip() for c in data.get("completion_criteria", []) if c.strip()][:10],
                attribute=attribute, skill_id=skill.id if skill else None, goal_id=goal.id if goal else None,
                milestone_id=data.get("milestone_id"), difficulty=data.get("difficulty") or (skill.current_difficulty if skill else 2),
                estimated_minutes=est, minimum_minutes=minimum, priority=data.get("priority", "medium"),
                scheduled_date=data.get("scheduled_date"), deadline=data.get("deadline"), host_category=host,
                source=data.get("source", "user"), touches=_touches(data.get("touches"), attribute), in_library=bool(data.get("in_library")))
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
    if "touches" in data:
        q.touches = _touches(data["touches"], q.attribute)
    q.skill_id, q.goal_id = (skill.id if skill else None), (goal.id if goal else None)
    if q.minimum_minutes > q.estimated_minutes:
        raise ApiError(400, "invalid_minutes", "The minimum version can't be longer than the full quest.")
    q.version += 1
    emit(db, player.id, "quest.updated", "quest", q.id)
    return view(db, q)


def list_quests(db: Session, player: m.Player, status: str | None, day: date | None, attribute: str | None,
                kind: str | None, goal_id: str | None, limit: int = 200, *, in_library: bool | None = None, upcoming: bool = False) -> list[dict]:
    q = select(m.Quest).where(m.Quest.player_id == player.id)
    if in_library is not None:
        q = q.where(m.Quest.in_library.is_(in_library))
    if upcoming:
        q = q.where(m.Quest.scheduled_date > local_date(player.timezone)).order_by(m.Quest.scheduled_date)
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
        if q.template_key in RETIRED_ACTIVATION_KEYS:
            raise ApiError(409, "retired_quest", "This setup quest has been retired. Open Status for your next real mission.")
        t = lc.start(state, now)
        if q.scheduled_date != today or q.in_library:       # picked from the week, the library or another day: it's today's now
            q.in_library = False
            from app.services.planning import add_to_today
            add_to_today(db, player, q.id, role="optional")
            t = lc.start(_state(q), now)
    elif name == "pause":
        t = lc.pause(state, now)
    elif name == "skip":
        t = lc.skip(state, kw["reason"])
        log_decision(db, player.id, code="quest_skipped", source="user", attribute=q.attribute,
                     title=f"{q.title} skipped", change=f"Reason: {kw['reason']}",
                     expected="It stays available", ref_type="quest", ref_id=q.id)
    elif name == "reschedule":
        t = lc.reschedule(state, kw["new_date"], today, prog.configs()[1].reschedule_limit, kw.get("confirm", False))
        log_decision(db, player.id, code="quest_rescheduled", source="user", attribute=q.attribute,
                     title=f"{q.title} moved to {kw['new_date'].isoformat()}",
                     ref_type="quest", ref_id=q.id)
    elif name == "cancel":
        t = lc.cancel(state, kw.get("reason"))
    else:
        raise ApiError(400, "invalid_action", "Unknown action.")
    _apply(q, t.state)
    from app.services.activation import on_quest_fact   # local import: activation builds on this module
    on_quest_fact(player, q)
    emit(db, player.id, f"quest.{t.event}", "quest", q.id, {"status": q.status})
    return view(db, q)


def when(db: Session, player: m.Player, quest_id: str, choice: str, day: date | None) -> dict:
    """Today, another day, or the library (QUEST-01). No reason asked, no limit, and nothing counts how often."""
    from app.services import planning
    q = owned(db, m.Quest, quest_id, player.id, "Quest", lock=True)
    if q.status not in ("planned", "paused", "skipped"):
        raise ApiError(409, "not_editable", "This quest can't be moved right now.")
    today = local_date(player.timezone)
    if choice == "date" and (day is None or day < today):
        raise ApiError(400, "invalid_date", "Pick today or a later day.")
    if q.status == "skipped":
        q.status, q.skip_reason = "planned", None
    if choice == "date" and day == today:
        choice = "today"
    q.in_library, q.scheduled_date, q.week_of = choice == "library", {"today": today, "library": None}.get(choice, day), None
    if q.source in ("template", "system") and q.return_path_id is None:
        q.source = "user"                    # the Player chose it, so it never lapses
    q.version += 1
    db.flush()
    out = {}
    if choice == "today":
        out = planning.add_to_today(db, player, q.id)
    else:
        planning.take_off_today(db, player, q.id)
    emit(db, player.id, "quest.when", "quest", q.id, {"when": choice})
    return view(db, q) | out


# ---------------------------------------------------------------- completion

def complete(db: Session, player: m.Player, quest_id: str, data: dict, if_match: str | None) -> dict:
    """The authoritative completion transaction. All-or-nothing: any error rolls everything back."""
    q = owned(db, m.Quest, quest_id, player.id, "Quest", lock=True)   # serialises concurrent completions
    check_version(q.version, if_match)
    now, day = utcnow(), local_date(player.timezone)
    cfg = prog.prog_cfg()
    if q.template_key in RETIRED_ACTIVATION_KEYS:
        raise ApiError(409, "retired_quest", "This setup quest has been retired and cannot earn progress.")
    if q.scheduled_date != day and q.status in ("planned", "paused", "in_progress"):      # "Already done it" from the week or the library
        from app.services.planning import add_to_today
        q.in_library = False
        add_to_today(db, player, q.id, role="optional")

    fb = fbk.validate_feedback(fbk.Feedback(
        outcome=QuestOutcome(data["outcome"]), actual_minutes=data["actual_minutes"], feel=Feel(data["feel"]),
        engagement=data["engagement"], blockers=tuple(Blocker(b) for b in data.get("blockers", [])),
        help=HelpLevel(data["help"]) if data.get("help") else None, learning=data.get("learning"),
        reflection=data.get("reflection")))
    t = lc.complete(_state(q), now, fb.outcome)
    _apply(q, t.state)

    db.add(m.QuestFeedback(quest_id=q.id, player_id=player.id, outcome=fb.outcome.value, actual_minutes=fb.actual_minutes,
                           feel=fb.feel.value, engagement=fb.engagement,
                           feel_explicit=data.get("feel_explicit", False), engagement_explicit=data.get("engagement_explicit", False),
                           help=fb.help.value if fb.help else None,
                           blockers=[b.value for b in fb.blockers], learning=fb.learning, reflection=fb.reflection,
                           local_date=day))

    skill = db.get(m.Skill, q.skill_id) if q.skill_id else None
    award = pg.quest_xp(pg.QuestAwardInput(
        quest_id=str(q.id), kind=QuestKind(q.kind), difficulty=q.difficulty, estimated_minutes=q.estimated_minutes,
        outcome=fb.outcome, help=fb.help if skill is not None else None,
        skill_verified_state=SkillState(skill.verified_state) if skill else SkillState.UNDISCOVERED,
        same_skill_completions_today=prog.same_skill_completions_on(db, player.id, skill.id, day) if skill else 0,
        xp_earned_today=prog.xp_earned_on(db, player.id, day)), cfg)
    prog.record_award(db, player.id, award, attribute=q.attribute, reason=q.title, at=now, day=day, quest_id=q.id,
                      skill_id=skill.id if skill else None)
    q.xp_awarded = award.amount

    evidence = None
    skill_changes: list[dict] = []
    adaptations: list[dict] = []
    if skill is not None and fb.outcome != QuestOutcome.NOT_CLEARED:   # an attempt that cleared nothing is not evidence
        kind = "trial" if (q.is_trial and fb.outcome == QuestOutcome.CLEARED) else "quest"
        e = m.Evidence(player_id=player.id, skill_id=skill.id, kind=kind, quest_id=q.id, occurred_at=now, local_date=day,
                       outcome=fb.outcome.value, difficulty=q.difficulty, help=fb.help.value if fb.help else None,
                       verified=True, note=fb.learning, idempotency_key=f"quest:{q.id}")
        db.add(e)
        db.flush()
        evidence = {"skill": skill.name, "skill_id": str(skill.id), "kind": kind}
        skill_changes = prog.advance_skill(db, player, skill, now, day)
    if skill is not None:
        adaptations = _adapt(db, player, q, skill, fb, now, day)

    bonuses = []
    # One player-only bridge to Level 2, after a real, fully cleared first mission.
    if (q.id == player.activation_quest_id and fb.outcome == QuestOutcome.CLEARED
            and evidence is not None):
        total = db.scalar(select(func.coalesce(func.sum(m.XpLedger.amount), 0)).where(
            m.XpLedger.player_id == player.id)) or 0
        amount = max(0, cfg.level_base - total)
        if amount:
            try:
                prog.record_award(db, player.id, pg.XPAward(amount, "activation:first_clear",
                                  (("First real mission · Level 2", f"+{amount}"),)), attribute=None,
                                  reason="First real mission cleared", at=now, day=day, quest_id=q.id)
                bonuses.append({"kind": "first_clear", "amount": amount})
            except DuplicateAward:
                pass
    if _daily_clear_reached(db, player, q, day):
        amount = prog.try_bonus(db, player.id, "daily_clear", day.isoformat(), attribute=None, at=now, day=day)
        if amount:
            bonuses.append({"kind": "daily_clear", "amount": amount})
            log_decision(db, player.id, code="daily_clear", source="progression",
                         title=f"Daily quest cleared on {day.isoformat()}", reasons=["Every core quest in today's plan is done"])
    attrs = {q.attribute} | ({skill.attribute} if skill else set())
    progress = prog.recompute(db, player, day, attrs)
    achievements = prog.check_achievements(db, player, now, day)
    from app.domain.safety import needs_help_card
    from app.services import character, return_paths
    help_card = needs_help_card(fb.learning, fb.reflection)       # checked in memory; a match is never stored
    whisper = character.after_quest(db, player, q, skill, day, fb.reflection, help_card)
    return_paths.on_result(db, player, q, day)
    from app.services.activation import on_quest_fact
    on_quest_fact(player, q)
    emit(db, player.id, "quest.completed", "quest", q.id, {"outcome": fb.outcome.value, "xp": award.amount})
    return {"quest": view(db, q), "xp": {"amount": award.amount, "lines": [list(l) for l in award.lines]},
            "activation_mission": q.id == player.activation_quest_id,
            "bonuses": bonuses, "evidence": evidence, "skill_changes": skill_changes, "progress": progress,
            "achievements": achievements, "adaptations": adaptations,
            "touched": q.touches if fb.outcome != QuestOutcome.NOT_CLEARED else None, "whisper": whisper, "safety": {"help_card": help_card},
            "daily_clear": any(b["kind"] == "daily_clear" for b in bonuses),
            "next_quest": _next_quest(db, player, q)}


def _next_quest(db: Session, player: m.Player, q: m.Quest) -> dict | None:
    if q.outcome != "cleared" or q.goal_id is None:
        return None
    next_q = db.scalars(select(m.Quest).where(m.Quest.player_id == player.id, m.Quest.goal_id == q.goal_id,
        m.Quest.id != q.id, m.Quest.status == "planned").order_by(m.Quest.created_at, m.Quest.id).limit(1)).first()
    return view(db, next_q) if next_q else None


def _daily_clear_reached(db: Session, player: m.Player, q: m.Quest, day: date) -> bool:
    plan = db.scalars(select(m.DailyPlan).where(m.DailyPlan.player_id == player.id, m.DailyPlan.local_date == day)).first()
    if plan is None:
        return False
    core = [i.quest_id for i in plan.items if i.role == "core"]
    if not core or q.id not in core:
        return False
    if set(core) <= {player.activation_quest_id}:   # the Act I quest alone is one small step, not a day's clear
        return False
    rows = db.scalars(select(m.Quest).where(m.Quest.id.in_(core))).all()
    return all(r.status == "done" and r.outcome in ("cleared", "partial") for r in rows)


def _adapt(db: Session, player: m.Player, q: m.Quest, skill: m.Skill, fb: fbk.Feedback, now, day: date) -> list[dict]:
    prev_rows = db.execute(select(m.QuestFeedback).join(m.Quest, m.Quest.id == m.QuestFeedback.quest_id)
                           .where(m.Quest.skill_id == skill.id, m.QuestFeedback.quest_id != q.id)
                           .order_by(m.QuestFeedback.created_at.desc()).limit(5)).scalars().all()
    previous = [fbk.PastAttempt(QuestOutcome(r.outcome), Feel(r.feel), HelpLevel(r.help) if r.help else None,
                                r.engagement if r.engagement_explicit else 3)
                for r in reversed(prev_rows) if r.feel_explicit or r.engagement_explicit]
    out = []
    skill.estimate_ratio = fbk.update_estimate_ratio(skill.estimate_ratio, fb.actual_minutes, q.estimated_minutes)
    skill.estimate_samples += 1
    # Defaults are transport compatibility values, not observed ratings.
    from dataclasses import replace
    row = db.get(m.QuestFeedback, q.id)
    rated = replace(fb, feel=fb.feel if row.feel_explicit else Feel.RIGHT,
                    engagement=fb.engagement if row.engagement_explicit else 3)
    for a in fbk.adaptations(rated, skill_name=skill.name, difficulty=q.difficulty, estimated_minutes=q.estimated_minutes,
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
