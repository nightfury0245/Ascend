"""The path to a goal: its steps, a range of dates at three paces, and the next small step (PATH-01)."""
from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.timeutil import local_date
from app.db import models as m
from app.domain import goal_path as gp
from app.services.common import emit, log_decision, owned

NEXT_STEP_MINUTES = 10


def _logged_by_week(db: Session, player: m.Player, g: m.Goal, today: date) -> list[int]:
    """Minutes logged for this goal in each full week since it began, oldest first, zeros included, eight at most."""
    F, Q = m.QuestFeedback, m.Quest
    began = local_date(player.timezone, g.created_at)
    this_week = today - timedelta(days=today.weekday())
    weeks = min(gp.MAX_WEEKS, max(0, (this_week - (began - timedelta(days=began.weekday()))).days // 7))
    start = this_week - timedelta(weeks=weeks)
    rows = db.execute(select(F.local_date, F.actual_minutes).join(Q, Q.id == F.quest_id).where(
        Q.goal_id == g.id, F.outcome.in_(("cleared", "partial")), F.local_date >= start, F.local_date < this_week)).all()
    out = [0] * weeks
    for d, minutes in rows:
        out[(d - start).days // 7] += minutes
    return out


def _minutes_left(db: Session, g: m.Goal) -> list[tuple[m.Milestone, float]]:
    skill = db.get(m.Skill, g.skill_id) if g.skill_id else None
    ratio = min(2.0, max(0.5, float(skill.estimate_ratio))) if skill and skill.estimate_ratio else 1.0
    F, Q = m.QuestFeedback, m.Quest
    out = []
    for ms in g.milestones:
        if ms.done_at:
            continue
        need = (ms.estimated_minutes or gp.DEFAULT_MILESTONE_MINUTES) * ratio
        done = db.scalar(select(func.coalesce(func.sum(F.actual_minutes), 0)).join(Q, Q.id == F.quest_id).where(Q.milestone_id == ms.id)) or 0
        out.append((ms, max(need * 0.1, need - done)))
    return out


def _range(f: gp.Forecast | None, today: date) -> dict | None:
    return None if f is None else {"from": (today + timedelta(weeks=f.low_weeks)).isoformat(), "to": (today + timedelta(weeks=f.high_weeks)).isoformat()}


def _next_step(db: Session, g: m.Goal, ms: m.Milestone | None) -> dict | None:
    if ms is None:
        return None
    Q = m.Quest
    q = db.scalars(select(Q).where(Q.goal_id == g.id, Q.status.in_(("in_progress", "paused", "planned")), Q.return_path_id.is_(None))
                   .order_by(Q.status == "planned", Q.in_library, Q.scheduled_date.nullslast(), Q.created_at).limit(1)).first()
    if q is not None:
        return {"quest_id": str(q.id), "title": q.title, "minutes": q.estimated_minutes, "milestone_id": str(ms.id)}
    return {"quest_id": None, "title": f"Begin: {ms.title}"[:160], "minutes": NEXT_STEP_MINUTES, "milestone_id": str(ms.id)}


def view(db: Session, player: m.Player, goal_id: str) -> dict:
    from app.services.planning import weekly_targets
    g = owned(db, m.Goal, goal_id, player.id, "Main quest")
    today = local_date(player.timezone)
    left = _minutes_left(db, g)
    weeks, first = gp.weekly_basis(_logged_by_week(db, player, g, today), weekly_targets(db, player).get(g.attribute, 0))
    dated = g.on_path and g.has_finish and g.status == "active" and bool(left)
    seed = f"{g.id}:{today.isoformat()}"
    total = sum(x for _, x in left)
    pace = gp.PACES[g.pace][1]
    average = sum(weeks) / len(weeks)
    ranges = {k: gp.forecast(int(total), weeks, f, f"{seed}:{k}", first) if dated else None for k, (_, f) in gp.PACES.items()}
    dated = dated and all(ranges.values())
    by_ms, running = {}, 0.0
    if dated:
        for ms, need in left:
            running += need
            by_ms[ms.id] = _range(gp.forecast(int(running), weeks, pace, f"{seed}:{g.pace}", first), today)
        by_ms[left[-1][0].id] = _range(ranges[g.pace], today)
    return {"goal_id": str(g.id), "title": g.title, "attribute": g.attribute, "on_path": g.on_path, "status": g.status, "has_finish": g.has_finish,
            "pace": g.pace, "first_guess": bool(dated and first), "range": _range(ranges[g.pace], today) if dated else None,
            "paces": [{"key": k, "label": label, "range": _range(ranges[k], today) if dated else None,
                       "minutes_a_week": int(round(average * f / 5) * 5)} for k, (label, f) in gp.PACES.items()],
            "milestones": [{"id": str(ms.id), "title": ms.title, "done": ms.done_at is not None, "estimated_minutes": ms.estimated_minutes,
                            "range": by_ms.get(ms.id)} for ms in g.milestones],
            "next_step": _next_step(db, g, left[0][0] if left else None), "version": gp.PATH_VERSION}


def put(db: Session, player: m.Player, goal_id: str, on_path: bool | None, pace: str | None, has_finish: bool | None) -> dict:
    db.refresh(player, with_for_update=True)
    g = owned(db, m.Goal, goal_id, player.id, "Main quest", lock=True)
    if on_path and not g.on_path:
        if g.status != "active":
            raise ApiError(409, "goal_inactive", "Only an active main quest can be your path.")
        db.execute(update(m.Goal).where(m.Goal.player_id == player.id, m.Goal.on_path.is_(True)).values(on_path=False))
        db.flush()
        g.on_path = True
        log_decision(db, player.id, code="path_chosen", source="user", attribute=g.attribute, title=f"Your path: {g.title}",
                     reasons=["Your choice"], expected="Ascend maps dates for one goal at a time", ref_type="goal", ref_id=g.id)
    elif on_path is False:
        g.on_path = False
    if pace is not None and pace != g.pace:
        log_decision(db, player.id, code="path_pace", source="user", attribute=g.attribute, title=f"{g.title}: {gp.PACES[pace][0].lower()}",
                     change=f"{gp.PACES[g.pace][0]} → {gp.PACES[pace][0]}", reasons=["Your choice"], expected="Its share of your week changes from the next plan",
                     ref_type="goal", ref_id=g.id)
        g.pace = pace
    if has_finish is not None:
        g.has_finish = has_finish
    db.flush()
    emit(db, player.id, "goal.path", "goal", g.id)
    return view(db, player, goal_id)


def current(db: Session, player: m.Player) -> dict | None:
    """The Status card: where you're heading."""
    g = db.scalars(select(m.Goal).where(m.Goal.player_id == player.id, m.Goal.on_path.is_(True), m.Goal.status == "active")).first()
    if g is None:
        return None
    v = view(db, player, str(g.id))
    return {k: v[k] for k in ("goal_id", "title", "attribute", "range", "first_guess")} | {
        "done": sum(x["done"] for x in v["milestones"]), "total": len(v["milestones"])}


def adopt_if_none(db: Session, player_id, goal: m.Goal) -> None:
    """The first active goal becomes the path; a later one waits to be chosen."""
    if goal.status == "active" and not db.scalar(select(m.Goal.id).where(m.Goal.player_id == player_id, m.Goal.on_path.is_(True)).limit(1)):
        goal.on_path = True
