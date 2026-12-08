"""Planning service: lazy day rollover, daily plan generation, check-in."""
from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.timeutil import local_date, local_day_bounds_utc, local_now, utcnow
from app.db import models as m
from app.domain import planning as pl
from app.domain.catalogue import ATTRIBUTES, STARTER_TEMPLATES
from app.domain.enums import AttributeKey, BlockCategory, Energy, PlanMode, Priority, QuestKind
from app.domain.progression import DayActivity
from app.services import progression as prog
from app.services.common import emit, log_decision
from app.services.returning import break_days, on_break

MAX_ROLLOVER_DAYS = 14


# ---------------------------------------------------------------- rollover

def day_activity(db: Session, player_id, day: date) -> m.DaySummary:
    plan = db.scalars(select(m.DailyPlan).where(m.DailyPlan.player_id == player_id, m.DailyPlan.local_date == day)).first()
    core_ids = [i.quest_id for i in plan.items if i.role == "core"] if plan else []
    core_cleared = 0
    if core_ids:
        core_cleared = db.scalar(select(func.count()).select_from(m.Quest).where(
            m.Quest.id.in_(core_ids), m.Quest.status == "done", m.Quest.outcome.in_(["cleared", "partial"]))) or 0
    F = m.QuestFeedback
    recorded = db.scalar(select(func.count()).select_from(F).where(F.player_id == player_id, F.local_date == day)) or 0
    honest = db.scalar(select(func.count()).select_from(F).where(F.player_id == player_id, F.local_date == day,
                                                                 F.outcome == "not_cleared")) or 0
    cap = db.get(m.Capacity, player_id)   # no visit that day: a day with no focus time set was rest anyway
    rest = plan.mode == "rest" if plan else bool(cap) and (cap.weekend_minutes if day.weekday() >= 5 else cap.weekday_minutes) == 0
    return m.DaySummary(player_id=player_id, local_date=day, rest=rest, core_planned=len(core_ids), core_cleared=core_cleared,
                        quests_recorded=recorded, honest_not_cleared=honest,
                        planned_minutes=plan.focus_minutes_planned if plan else 0, xp=prog.xp_earned_on(db, player_id, day))


def history(db: Session, player_id, before: date, days: int = 21) -> list[DayActivity]:
    rows = db.scalars(select(m.DaySummary).where(m.DaySummary.player_id == player_id, m.DaySummary.local_date < before,
                                                 m.DaySummary.local_date >= before - timedelta(days=days))
                      .order_by(m.DaySummary.local_date))
    return [DayActivity(r.local_date, r.core_planned, r.core_cleared, r.quests_recorded, r.honest_not_cleared) for r in rows]


def _accepted(db: Session, player: m.Player) -> set:
    """Missions the Player accepted in the Quest Builder: written by the AI, but chosen by the Player like their own quests."""
    return set(db.scalars(select(m.QuestBuild.quest_id).where(m.QuestBuild.player_id == player.id, m.QuestBuild.quest_id.is_not(None))))


def _pinned(db: Session, player: m.Player, day: date) -> m.Quest | None:
    """The quest the Player kept for this day the evening before, while it is still open."""
    return db.scalars(select(m.Quest).join(m.TomorrowPin, m.TomorrowPin.quest_id == m.Quest.id).where(
        m.TomorrowPin.player_id == player.id, m.TomorrowPin.local_date == day, m.Quest.status == "planned")).first()


def ensure_rollover(db: Session, player: m.Player, now: datetime | None = None) -> None:
    """Close every past local day once: summaries, snapshots; release stale quests."""
    if player.onboarding_completed_at is None:
        return
    today = local_date(player.timezone, now)
    if player.last_rollover_date is not None and player.last_rollover_date >= today:
        return
    db.refresh(player, with_for_update=True)          # serialise concurrent first-requests of the day
    if player.last_rollover_date is not None and player.last_rollover_date >= today:
        return
    now = now or utcnow()
    start = max((player.last_rollover_date or today - timedelta(days=1)), today - timedelta(days=MAX_ROLLOVER_DAYS))
    d = start
    while d < today:
        if db.get(m.DaySummary, (player.id, d)) is None:
            db.add(day_activity(db, player.id, d))
            db.flush()
        prog.recompute(db, player, d)
        d += timedelta(days=1)
    pinned = _pinned(db, player, today)
    if pinned and (pinned.scheduled_date is None or pinned.scheduled_date < today):
        pinned.scheduled_date = today        # kept last night: it stays for today instead of lapsing
        db.flush()
    released = expired = 0
    accepted = _accepted(db, player)
    for q in db.scalars(select(m.Quest).where(m.Quest.player_id == player.id, m.Quest.status == "planned",
                                              m.Quest.scheduled_date < today)):
        if q.source == "user" or q.id in accepted:
            q.scheduled_date = None          # back to your pool, no penalty
            released += 1
        else:
            q.status = "expired"             # System suggestions simply lapse
            expired += 1
        q.version += 1
    if released or expired:
        log_decision(db, player.id, code="rollover_release", source="rollover",
                     title="Yesterday's unstarted quests were released",
                     change=f"{released} returned to your quest pool, {expired} suggestions lapsed",
                     reasons=["Nothing piles up as backlog"], at=now)
    if player.recovery_until is not None and player.recovery_until < today:
        player.recovery_until = None
    player.last_rollover_date = today
    prog.recompute(db, player, today)
    emit(db, player.id, "day.rolled_over", "player", player.id, {"date": today.isoformat()})


# ---------------------------------------------------------------- plan generation

def _profile(db: Session, player: m.Player, day: date, now: datetime, not_before: bool) -> tuple[pl.DayProfile, m.DailyCheckin | None]:
    cap = db.get(m.Capacity, player.id)
    if cap is None:
        raise ApiError(409, "onboarding_required", "Finish setting up your Player first.")
    checkin = db.get(m.DailyCheckin, (player.id, day))
    minutes = cap.weekend_minutes if day.weekday() >= 5 else cap.weekday_minutes
    if checkin and checkin.focus_minutes is not None:
        minutes = checkin.focus_minutes
    elif player.capacity_delta_date == day:
        minutes = max(0, minutes + player.capacity_delta_minutes)
    blocks = tuple(pl.TimeBlock(b.start_time, b.end_time, BlockCategory(b.category), b.label)
                   for b in db.scalars(select(m.ProtectedBlock).where(m.ProtectedBlock.player_id == player.id,
                                                                     m.ProtectedBlock.active.is_(True)))
                   if day.weekday() in b.days_of_week)
    nb = None
    if not_before:
        ln = local_now(player.timezone, now)
        if ln.date() == day:
            nb = ln.time().replace(second=0, microsecond=0)
    return pl.DayProfile(local_date=day, timezone=player.timezone, wake=cap.wake_time, sleep=cap.sleep_time,
                         focus_minutes=minutes, energy=Energy(checkin.energy) if checkin else Energy.MEDIUM,
                         preferred_window=cap.preferred_window, blocks=blocks, not_before=nb), checkin


def _from_template(db: Session, player: m.Player, t, day: date) -> m.Quest:
    sk = db.scalars(select(m.Skill).where(m.Skill.player_id == player.id, m.Skill.attribute == t.attribute.value,
                                          m.Skill.key == t.skill).limit(1)).first()
    q = m.Quest(player_id=player.id, kind=t.kind.value, title=t.title, description=t.description,
                expected_outcome=t.expected_outcome, completion_criteria=list(t.completion_criteria),
                attribute=t.attribute.value, skill_id=sk.id if sk else None, difficulty=t.difficulty,
                estimated_minutes=t.estimated_minutes, minimum_minutes=t.minimum_minutes, priority="low",
                scheduled_date=day, host_category=t.host_category.value if t.host_category else None,
                source="template", template_key=t.key)
    db.add(q)
    db.flush()
    return q


def generate(db: Session, player: m.Player, now: datetime | None = None, *, replan: bool = False) -> m.DailyPlan:
    now = now or utcnow()
    day = local_date(player.timezone, now)
    _, pcfg = prog.configs()
    profile, checkin = _profile(db, player, day, now, not_before=replan)

    existing = db.scalars(select(m.DailyPlan).where(m.DailyPlan.player_id == player.id, m.DailyPlan.local_date == day)
                          .with_for_update()).first()
    accepted = _accepted(db, player)
    locked: list[m.PlanItem] = []
    if existing is not None:
        planned = {q.id: q for q in db.scalars(select(m.Quest).where(m.Quest.id.in_([i.quest_id for i in existing.items])))}
        locked = [i for i in existing.items if i.quest_id in planned and (
            planned[i.quest_id].status != "planned" or (i.quest_id in accepted and planned[i.quest_id].scheduled_date == day))]
    locked_ids = {i.quest_id for i in locked}
    # finished quests use up the minutes the player logged, not the plan's estimate
    logged = dict(db.execute(select(m.QuestFeedback.quest_id, m.QuestFeedback.actual_minutes)
                             .where(m.QuestFeedback.quest_id.in_(locked_ids))).all()) if locked_ids else {}
    used_focus = sum(logged.get(i.quest_id, i.minutes) for i in locked if i.protected_block_label is None)
    profile = pl.with_overrides(profile, focus_minutes=max(0, profile.focus_minutes - used_focus))

    prios = {r.attribute: r.priority for r in db.scalars(select(m.AttributeSetting).where(m.AttributeSetting.player_id == player.id))}
    progress = {r.attribute: r for r in db.scalars(select(m.AttributeProgress).where(m.AttributeProgress.player_id == player.id))}
    contexts = {AttributeKey(k): pl.AttributeContext(AttributeKey(k), Priority(v),
                (day - progress[k].last_evidence_date).days if k in progress and progress[k].last_evidence_date else None)
                for k, v in prios.items()}
    ns = db.get(m.NorthStar, player.id)
    values = frozenset(ns.values) if ns else frozenset()

    quests = db.scalars(select(m.Quest).where(
        m.Quest.player_id == player.id, m.Quest.status == "planned",
        (m.Quest.scheduled_date.is_(None)) | (m.Quest.scheduled_date == day))).all()
    goals = {g.id: g for g in db.scalars(select(m.Goal).where(m.Goal.player_id == player.id))}
    skills = {s.id: s for s in db.scalars(select(m.Skill).where(m.Skill.player_id == player.id))}
    candidates = []
    kept = _pinned(db, player, day)
    chosen = accepted | ({kept.id} if kept else set())
    first_mission = player.activation_quest_id if player.activation_stage in ("mission_selected", "quest_opened", "quest_started") else None
    for q in quests:
        if q.id in locked_ids:
            continue
        if first_mission and q.id != first_mission and q.source != "user" and q.id not in chosen:
            continue  # one system mission to begin; user-added work remains available
        g = goals.get(q.goal_id) if q.goal_id else None
        if g is not None and g.status != "active":
            continue
        sk = skills.get(q.skill_id) if q.skill_id else None
        candidates.append(pl.Candidate(
            id=str(q.id), title=q.title, attribute=AttributeKey(q.attribute), skill_id=str(q.skill_id) if q.skill_id else None,
            kind=QuestKind(q.kind), difficulty=q.difficulty, estimated_minutes=q.estimated_minutes,
            minimum_minutes=q.minimum_minutes, quest_priority=q.priority, goal_priority=g.priority if g else None,
            deadline=q.deadline or (g.target_date if g else None), reschedule_count=q.reschedule_count,
            host_category=BlockCategory(q.host_category) if q.host_category else None,
            north_star_values=frozenset({g.serves_value}) if g and g.serves_value else frozenset(),
            estimate_ratio=float(sk.estimate_ratio) if sk and sk.estimate_ratio else 1.0,
            pinned=q.scheduled_date == day and (q.source == "user" or q.id in chosen)))
    covered = {c.attribute for c in candidates}
    awakened = {(AttributeKey(s.attribute), s.key) for s in skills.values() if s.awakened_at and s.parent_id is None}
    private = {(AttributeKey(s.attribute), s.key) for s in skills.values() if s.is_private}
    templates = pl.candidates_from_templates(STARTER_TEMPLATES, {k: c.priority for k, c in contexts.items()},
                                             awakened, covered, private)
    if not first_mission:
        candidates.extend(templates)

    requested = PlanMode(checkin.requested_mode) if checkin and checkin.requested_mode else None
    if on_break(db, player, day):
        requested = PlanMode.REST
    result = pl.plan_day(pl.PlanRequest(profile=profile, attributes=contexts, candidates=tuple(candidates),
                                        history=tuple(history(db, player.id, day)), north_star_values=values,
                                        requested_mode=requested, recovery_until=player.recovery_until,
                                        break_days=frozenset(break_days(db, player.id, day))), pcfg)
    if result.recovery_triggered and (player.recovery_until is None or player.recovery_until < day):
        player.recovery_until = day + timedelta(days=pcfg.recovery_days - 1)
        log_decision(db, player.id, code="recovery_started", source="planner", title="Recovery protocol started",
                     change=f"Focus capped at {pcfg.recovery_budget_cap} min, one core quest, no bonus quests for {pcfg.recovery_days} days",
                     reasons=[result.notes[0]] if result.notes else [], expected="A lighter path back in, with nothing owed")

    # materialise chosen template suggestions as real quests (they lapse at rollover if unused)
    tmpl_by_key = {f"template:{t.key}": t for t in STARTER_TEMPLATES}
    id_map: dict[str, m.Quest] = {str(q.id): q for q in quests}
    for item in result.items:
        if item.candidate_id in tmpl_by_key:
            id_map[item.candidate_id] = _from_template(db, player, tmpl_by_key[item.candidate_id], day)
    for item in result.items:
        q = id_map.get(item.candidate_id)
        if q is not None and q.scheduled_date is None:
            q.scheduled_date = day

    plan = existing or m.DailyPlan(player_id=player.id, local_date=day, mode=result.mode.value, budget_minutes=0,
                                   focus_minutes_planned=0, generated_at=now)
    if existing is not None:
        for i in list(plan.items):
            if i.quest_id not in locked_ids:
                plan.items.remove(i)
    plan.mode, plan.budget_minutes = result.mode.value, result.budget_minutes + used_focus
    plan.focus_minutes_planned = result.focus_minutes_planned + used_focus
    plan.notes = list(result.notes)
    if locked and not result.items:
        plan.notes = [n for n in plan.notes if not n.startswith("Nothing fits today.")]
        plan.notes.append("No extra work was added. Your current quests stay in place.")
    titles = {str(q.id): q.title for q in quests} | {k: t.title for k, t in tmpl_by_key.items()}
    plan.deferred = [{"quest_id": cid if not cid.startswith("template:") else None, "title": titles.get(cid, cid), "reason": r}
                     for cid, r in result.deferred if not cid.startswith("template:")]
    plan.generated_at, plan.version = now, (plan.version or 0) + 1
    pos = len(locked)
    for item in result.items:
        q = id_map.get(item.candidate_id)
        if q is None:
            continue
        plan.items.append(m.PlanItem(quest_id=q.id, role=item.role.value, start_at=item.start_utc,
                                     end_at=item.end.astimezone(item.start_utc.tzinfo), minutes=item.minutes,
                                     trimmed=item.trimmed, protected_block_label=item.in_protected_block,
                                     reason=item.reason, position=pos))
        pos += 1
    db.add(plan)
    db.flush()
    if result.mode in (PlanMode.LOW_ENERGY, PlanMode.MINIMUM, PlanMode.REST):
        log_decision(db, player.id, code=f"plan_{result.mode.value}", source="planner",
                     title={"low_energy": "Plan trimmed for low energy", "minimum": "Minimum Clear offered",
                            "rest": "Rest day"}[result.mode.value],
                     reasons=list(result.notes[:2]), expected="Continuity kept without strain", at=now)
    emit(db, player.id, "plan.generated", "plan", plan.id, {"date": day.isoformat(), "mode": plan.mode})
    return plan


def add_to_today(db: Session, player: m.Player, quest_id, minutes: int) -> None:
    """Put a mission the Player just accepted into today's plan, whatever the lane priority or remaining budget."""
    now = utcnow()
    plan = db.scalars(select(m.DailyPlan).where(m.DailyPlan.player_id == player.id,
                      m.DailyPlan.local_date == local_date(player.timezone, now)).with_for_update()).first() or generate(db, player, now)
    if any(i.quest_id == quest_id for i in plan.items):
        return
    plan.items.append(m.PlanItem(quest_id=quest_id, role="optional", start_at=now, end_at=now + timedelta(minutes=minutes), minutes=minutes,
                                 reason="You accepted this mission for today.", position=len(plan.items)))
    plan.focus_minutes_planned += minutes
    plan.version += 1
    db.flush()


def tomorrow_ready(player: m.Player, plan: dict) -> bool:
    """Offer tomorrow's first step once today's plan is finished, or from 7 pm."""
    items = [i["quest"] for i in plan["items"] if i["role"] != "exploration"]
    finished = any(q["status"] == "done" for q in items) and not any(q["status"] in ("planned", "in_progress", "paused") for q in items)
    return finished or local_now(player.timezone).hour >= 19


def tomorrow(db: Session, player: m.Player) -> dict:
    """What tomorrow's plan would hold if nothing changes: the real rollover and planner, run in a savepoint and undone."""
    day = local_date(player.timezone) + timedelta(days=1)
    kept = _pinned(db, player, day)
    if kept:
        return {"date": day.isoformat(), "kept": True, "options": [_option(str(kept.id), kept.title, kept.attribute, kept.estimated_minutes, None)]}
    known = {str(i) for i in db.scalars(select(m.Quest.id).where(m.Quest.player_id == player.id))}
    start = local_day_bounds_utc(player.timezone, day)[0]
    savepoint = db.begin_nested()
    try:
        ensure_rollover(db, player, start)
        items = plan_view(db, player, generate(db, player, start))["items"]
        keys = {str(i): k for i, k in db.execute(select(m.Quest.id, m.Quest.template_key).where(m.Quest.player_id == player.id))}
    finally:
        savepoint.rollback()
    items = sorted((i for i in items if i["role"] != "exploration"), key=lambda i: i["role"] != "core")[:3]
    return {"date": day.isoformat(), "kept": False, "options": [
        _option(i["quest"]["id"] if i["quest"]["id"] in known else f"template:{keys[i['quest']['id']]}",
                i["quest"]["title"], i["quest"]["attribute"], i["minutes"], i["start_at"]) for i in items]}


def _option(ref: str, title: str, attribute: str, minutes: int, start_at: str | None) -> dict:
    return {"ref": ref, "title": title, "attribute": attribute, "minutes": minutes, "start_at": start_at}


def keep_for_tomorrow(db: Session, player: m.Player, ref: str) -> dict:
    db.refresh(player, with_for_update=True)
    offer = tomorrow(db, player)
    if offer["kept"]:
        return offer                          # a retry changes nothing
    if ref not in [o["ref"] for o in offer["options"]]:
        raise ApiError(409, "stale_option", "Tomorrow's options changed. Pick again.")
    day = date.fromisoformat(offer["date"])
    template = next((t for t in STARTER_TEMPLATES if f"template:{t.key}" == ref), None)
    quest_id = _from_template(db, player, template, day).id if template else uuid.UUID(ref)
    db.merge(m.TomorrowPin(player_id=player.id, local_date=day, quest_id=quest_id))
    db.flush()
    emit(db, player.id, "tomorrow.kept", "quest", quest_id)
    return tomorrow(db, player)


def plan_view(db: Session, player: m.Player, plan: m.DailyPlan | None) -> dict | None:
    if plan is None:
        return None
    from app.services.quests import view
    qs = {q.id: q for q in db.scalars(select(m.Quest).where(m.Quest.id.in_([i.quest_id for i in plan.items])))}
    items = []
    for i in sorted(plan.items, key=lambda x: x.start_at):
        q = qs.get(i.quest_id)
        if q is None:
            continue
        items.append({"id": str(i.id), "role": i.role, "start_at": i.start_at.isoformat(), "end_at": i.end_at.isoformat(),
                      "minutes": i.minutes, "trimmed": i.trimmed, "protected_block": i.protected_block_label,
                      "reason": i.reason, "quest": view(db, q)})
    core = [x for x in items if x["role"] == "core"]
    act1 = str(player.activation_quest_id) if player.activation_quest_id else None
    cleared = any(x["quest"]["id"] != act1 for x in core) and         all(x["quest"]["status"] == "done" and x["quest"]["outcome"] in ("cleared", "partial") for x in core)
    return {"id": str(plan.id), "date": plan.local_date.isoformat(), "mode": plan.mode, "budget_minutes": plan.budget_minutes,
            "focus_minutes_planned": plan.focus_minutes_planned, "notes": plan.notes, "deferred": plan.deferred,
            "items": items, "daily_clear": cleared, "version": plan.version, "generated_at": plan.generated_at.isoformat(),
            "recovery_until": player.recovery_until.isoformat() if player.recovery_until else None}


def today_plan(db: Session, player: m.Player, now: datetime | None = None) -> dict:
    day = local_date(player.timezone, now)
    plan = db.scalars(select(m.DailyPlan).where(m.DailyPlan.player_id == player.id, m.DailyPlan.local_date == day)).first()
    if plan is None:
        plan = generate(db, player, now)
    return plan_view(db, player, plan)


def plan_for(db: Session, player: m.Player, day: date) -> dict | None:
    plan = db.scalars(select(m.DailyPlan).where(m.DailyPlan.player_id == player.id, m.DailyPlan.local_date == day)).first()
    return plan_view(db, player, plan)


def checkin(db: Session, player: m.Player, energy: str, focus_minutes: int | None, mode: str | None,
            note: str | None, now: datetime | None = None) -> dict:
    now = now or utcnow()
    day = local_date(player.timezone, now)
    if mode not in (None, "minimum", "rest"):
        raise ApiError(400, "invalid_mode", "Mode is minimum or rest.")
    if focus_minutes is not None and not 0 <= focus_minutes <= 600:
        raise ApiError(400, "invalid_minutes", "Focus minutes are 0 to 600.")
    c = db.get(m.DailyCheckin, (player.id, day)) or m.DailyCheckin(player_id=player.id, local_date=day, energy=energy)
    c.energy, c.focus_minutes, c.requested_mode, c.note = energy, focus_minutes, mode, note
    db.add(c)
    db.flush()
    plan = generate(db, player, now, replan=True)
    emit(db, player.id, "checkin.saved", "player", player.id, {"date": day.isoformat()})
    return plan_view(db, player, plan)


__all__ = ["ensure_rollover", "generate", "today_plan", "checkin", "plan_for", "plan_view", "update"]
