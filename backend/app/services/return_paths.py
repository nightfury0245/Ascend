"""Finding the way back to a Strong lane (ADAPT-03). Rules in domain/return_path.py.

The Player sees one small quest right after something they already enjoy, and "Why this quest?". Never a gap or a count.
"""
from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.timeutil import local_date, started_on, utcnow
from app.db import models as m
from app.domain import return_path as rp
from app.domain.catalogue import ATTRIBUTES, STARTER_TEMPLATES
from app.domain.enums import LANES, AttributeKey
from app.services.common import emit, log_decision
from app.services.returning import on_break

LIVE = ("active", "asked")
OPEN = ("planned", "in_progress", "paused")
REST_DAYS = 14                    # after a path ends, that lane isn't shaped again for a while


def live(db: Session, player: m.Player) -> m.ReturnPath | None:
    return db.scalars(select(m.ReturnPath).where(m.ReturnPath.player_id == player.id, m.ReturnPath.status.in_(LIVE))).first()


def _open_quest(db: Session, path: m.ReturnPath) -> m.Quest | None:
    return db.scalars(select(m.Quest).where(m.Quest.return_path_id == path.id, m.Quest.status.in_(OPEN))).first()


def _set_aside(db: Session, path: m.ReturnPath) -> None:
    """Take today's shaped quest off the plan without a trace. The Player's own quest only goes back to waiting."""
    q = _open_quest(db, path)
    if q is None:
        return
    if q.id == path.base_quest_id:
        q.scheduled_date, q.return_path_id = None, None
    else:
        q.status = "cancelled"
    q.version += 1
    for item in db.scalars(select(m.PlanItem).join(m.DailyPlan, m.DailyPlan.id == m.PlanItem.plan_id).where(
            m.DailyPlan.player_id == path.player_id, m.PlanItem.quest_id == q.id)):
        db.delete(item)
    db.flush()
    db.expire_all()


def end(db: Session, path: m.ReturnPath, status: str) -> None:
    _set_aside(db, path)
    path.status = status
    db.flush()


def _start(db: Session, player: m.Player, lane: str, enjoying: str, today: date) -> m.ReturnPath:
    goal = db.scalars(select(m.Goal).where(m.Goal.player_id == player.id, m.Goal.attribute == lane, m.Goal.status == "active")
                      .order_by(m.Goal.on_path.desc(), m.Goal.position).limit(1)).first()
    Q = m.Quest
    base = db.scalars(select(Q).where(Q.player_id == player.id, Q.attribute == lane, Q.status == "planned", Q.source == "user", Q.in_library.is_(False))
                      .order_by((Q.goal_id == goal.id).desc() if goal else Q.created_at, Q.created_at).limit(1)).first()
    milestone = next((x for x in goal.milestones if not x.done_at), None) if goal else None
    template = next(t for t in STARTER_TEMPLATES if t.attribute.value == lane)
    title = base.title if base else milestone.title if milestone else template.title
    full = base.estimated_minutes if base else 45 if milestone else template.estimated_minutes
    F = m.QuestFeedback
    anchor = db.execute(select(Q.title, func.count()).join(F, F.quest_id == Q.id).where(
        F.player_id == player.id, Q.attribute == enjoying, F.outcome == "cleared", F.local_date > today - timedelta(days=14))
        .group_by(Q.title).order_by(func.count().desc(), Q.title).limit(1)).first()
    path = m.ReturnPath(player_id=player.id, attribute=lane, enjoying=enjoying, goal_id=goal.id if goal else None,
                        base_quest_id=base.id if base else None, base_title=title, full_minutes=max(10, min(90, full)),
                        anchor_title=anchor[0] if anchor else None, next_on=today)
    db.add(path)
    db.flush()
    return path


def _offer(db: Session, player: m.Player, path: m.ReturnPath, today: date) -> m.Quest:
    minutes = rp.minutes(path.step, path.full_minutes)
    title, line = rp.wording(path.step, path.full_minutes, path.base_title)
    base = db.get(m.Quest, path.base_quest_id) if path.base_quest_id else None
    if rp.is_full(path.step, path.full_minutes) and base is not None and base.status == "planned":
        base.scheduled_date, base.return_path_id = today, path.id
        db.flush()
        return base
    goal = db.get(m.Goal, path.goal_id) if path.goal_id else None
    skill_id = base.skill_id if base else goal.skill_id if goal else None
    q = m.Quest(player_id=player.id, kind="main" if goal else "daily", title=title, description=line, expected_outcome=title,
                completion_criteria=["You opened it"] if path.step == 0 else [f"About {minutes} minutes on it"], attribute=path.attribute,
                skill_id=skill_id, goal_id=goal.id if goal and goal.status == "active" else None, difficulty=1,
                estimated_minutes=minutes, minimum_minutes=min(minutes, 2), priority="medium", scheduled_date=today, source="system",
                template_key="return", return_path_id=path.id)
    db.add(q)
    db.flush()
    return q


def ensure(db: Session, player: m.Player, today: date) -> m.Quest | None:
    """Start, continue or end the one path a Player can have. Returns today's shaped quest, if there is one."""
    path = live(db, player)
    if path is not None and not player.shape_quests:
        end(db, path, "off")
        return None
    if path is None:
        S, Q, F, R = m.AttributeSetting, m.Quest, m.QuestFeedback, m.ReturnPath
        began = started_on(player) or today
        cleared = dict(db.execute(select(Q.attribute, func.count()).join(F, F.quest_id == Q.id).where(
            F.player_id == player.id, F.outcome.in_(("cleared", "partial")), F.local_date > today - timedelta(days=rp.QUIET_DAYS)).group_by(Q.attribute)).all())
        resting = set(db.scalars(select(R.attribute).where(R.player_id == player.id, R.updated_at > utcnow() - timedelta(days=REST_DAYS))))
        lanes = [rp.LaneWeek(s.attribute, "maintain" if s.attribute in resting else s.priority, cleared.get(s.attribute, 0),
                             min((today - local_date(player.timezone, s.updated_at)).days, (today - began).days))
                 for s in sorted(db.scalars(select(S).where(S.player_id == player.id)), key=lambda s: LANES.index(s.attribute))]
        found = rp.should_start(lanes, on_break=on_break(db, player, today), enabled=player.shape_quests)
        if found is None:
            return None
        path = _start(db, player, *found, today)
    if path.status != "active" or path.next_on > today or on_break(db, player, today):
        return None
    return _open_quest(db, path) or _offer(db, player, path, today)


def on_result(db: Session, player: m.Player, q: m.Quest, day: date) -> None:
    path = db.get(m.ReturnPath, q.return_path_id) if q.return_path_id else None
    if path is None or path.status != "active" or q.outcome not in ("cleared", "partial"):
        return
    path.step, path.status = rp.on_clear(path.step, path.full_minutes)
    path.not_today_count, path.next_on = 0, day + timedelta(days=1)


def not_today(db: Session, player: m.Player, q: m.Quest) -> dict:
    """No reason asked, no XP change, and nothing the Player can see counts it."""
    path = db.get(m.ReturnPath, q.return_path_id) if q.return_path_id else None
    if path is None or path.status != "active":
        raise ApiError(409, "not_shaped", "Pick another day for this quest instead.")
    path.step, path.not_today_count, status = rp.on_not_today(path.step, path.not_today_count, path.full_minutes)
    path.status, path.next_on = status, local_date(player.timezone) + timedelta(days=1)
    db.flush()
    _set_aside(db, path)
    return {"question": status == "asked"}


def question(db: Session, player: m.Player) -> dict | None:
    path = live(db, player)
    return None if path is None or path.status != "asked" else {"lane": path.attribute, "enjoying": path.enjoying}


def answer(db: Session, player: m.Player, choice: str) -> None:
    from app.services.players import set_priority
    path = live(db, player)
    if path is None or path.status != "asked":
        return
    lane, enjoying = path.attribute, path.enjoying
    if choice == "focus":            # keep going, as small as it gets
        path.status, path.step, path.not_today_count, path.next_on = "active", 0, 0, local_date(player.timezone) + timedelta(days=1)
    else:
        end(db, path, "off")
        set_priority(db, player, enjoying, "focus")
        if choice == "enjoying":
            set_priority(db, player, lane, "maintain")
    log_decision(db, player.id, code="energy_chosen", source="user", attribute=enjoying if choice != "focus" else lane,
                 title="You chose where your energy goes", change=" and ".join(
                     ATTRIBUTES[AttributeKey(k)].name for k in ([lane] if choice == "focus" else [enjoying] if choice == "enjoying" else [enjoying, lane])),
                 reasons=["Your choice"])
    emit(db, player.id, "energy.chosen", "player", player.id, {"choice": choice})


def on_strength(db: Session, player: m.Player, lane: str, priority: str) -> None:
    path = live(db, player)
    if path is not None and path.attribute == lane and priority != "focus":
        end(db, path, "off")


def shaped_view(db: Session, q: m.Quest) -> dict | None:
    path = db.get(m.ReturnPath, q.return_path_id) if q.return_path_id else None
    if path is None:
        return None
    name = ATTRIBUTES[AttributeKey(path.attribute)].name
    return {"after": path.anchor_title, "why": f"You set {name} to Strong. Ascend sizes its quests so they’re easy to start, "
                                              "and grows them as you go. You can turn this off in Player."}
