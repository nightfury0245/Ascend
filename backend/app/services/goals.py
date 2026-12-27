"""Goals (main quests in the UI) and milestones."""
from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.timeutil import local_date, utcnow
from app.db import models as m
from app.domain import lifecycle as lc
from app.domain.enums import GoalStatus
from app.services import progression as prog
from app.services.common import check_version, emit, log_decision, owned
from app.services.players import create_goal_record


def goal_dict(db: Session, g: m.Goal) -> dict:
    done = [ms for ms in g.milestones if ms.done_at]
    open_quests = db.scalar(select(func.count()).select_from(m.Quest).where(
        m.Quest.goal_id == g.id, m.Quest.status.in_(["planned", "in_progress", "paused"]))) or 0
    last = db.scalar(select(func.max(m.Quest.completed_at)).where(m.Quest.goal_id == g.id))
    return {"id": str(g.id), "title": g.title, "description": g.description, "why": g.why, "serves_value": g.serves_value,
            "attribute": g.attribute, "also_builds": g.also_builds, "skill_id": str(g.skill_id) if g.skill_id else None,
            "status": g.status, "priority": g.priority, "target_date": g.target_date.isoformat() if g.target_date else None,
            "position": g.position, "version": g.version, "on_path": g.on_path, "pace": g.pace, "has_finish": g.has_finish,
            "milestones": [{"id": str(ms.id), "title": ms.title, "position": ms.position,
                            "estimated_minutes": ms.estimated_minutes,
                            "done_at": ms.done_at.isoformat() if ms.done_at else None} for ms in g.milestones],
            "progress": {"done": len(done), "total": len(g.milestones)},
            "open_quests": open_quests, "last_progress": last.isoformat() if last else None,
            "completed_at": g.completed_at.isoformat() if g.completed_at else None}


def list_goals(db: Session, player: m.Player, attribute: str | None, status: str | None) -> list[dict]:
    q = select(m.Goal).where(m.Goal.player_id == player.id)
    if attribute:
        q = q.where(m.Goal.attribute == attribute)
    if status:
        q = q.where(m.Goal.status == status)
    else:
        q = q.where(m.Goal.status != "archived")
    return [goal_dict(db, g) for g in db.scalars(q.order_by(m.Goal.position, m.Goal.created_at))]


def create_goal(db: Session, player: m.Player, data: dict) -> dict:
    if not data["title"].strip():
        raise ApiError(400, "invalid_title", "Give the main quest a title.")
    g = create_goal_record(db, player, data)
    log_decision(db, player.id, code="goal_created", source="user", attribute=g.attribute,
                 title=f"Main quest declared: {g.title}", expected="The planner gives its quests weight from the next plan",
                 ref_type="goal", ref_id=g.id)
    emit(db, player.id, "goal.created", "goal", g.id)
    from app.services.character import surprise
    return goal_dict(db, g) | {"new_title": surprise(db, player, local_date(player.timezone))}


def update_goal(db: Session, player: m.Player, goal_id: str, data: dict, if_match: str | None) -> dict:
    g = owned(db, m.Goal, goal_id, player.id, "Main quest", lock=True)
    check_version(g.version, if_match)
    for k in ("title", "description", "why", "serves_value", "priority", "target_date"):
        if k in data and data[k] is not None:
            setattr(g, k, data[k].strip()[:160] if k == "title" else data[k])
    if data.get("has_finish") is not None:
        g.has_finish = data["has_finish"]
    if data.get("clear_target_date"):
        g.target_date = None
    if data.get("also_builds") is not None:
        g.also_builds = [a for a in data["also_builds"] if a != g.attribute]
    g.version += 1
    emit(db, player.id, "goal.updated", "goal", g.id)
    return goal_dict(db, g)


def change_status(db: Session, player: m.Player, goal_id: str, status: str, if_match: str | None) -> dict:
    g = owned(db, m.Goal, goal_id, player.id, "Main quest", lock=True)
    check_version(g.version, if_match)
    new = lc.change_goal_status(GoalStatus(g.status), GoalStatus(status))
    now, day = utcnow(), local_date(player.timezone)
    if new == GoalStatus.COMPLETED:
        g.completed_at = now
        prog.try_bonus(db, player.id, "goal", str(g.id), attribute=g.attribute, at=now, day=day)
        prog.recompute(db, player, day, {g.attribute})
        prog.check_achievements(db, player, now, day)
    if new == GoalStatus.ARCHIVED:
        g.archived_at = now
    if new == GoalStatus.ACTIVE:
        g.archived_at = None
    g.status = new.value
    if new != GoalStatus.ACTIVE and g.on_path:      # the next active goal, in the Player's own order, takes the path
        g.on_path = False
        db.flush()
        nxt = db.scalars(select(m.Goal).where(m.Goal.player_id == player.id, m.Goal.status == "active", m.Goal.id != g.id)
                         .order_by(m.Goal.position, m.Goal.created_at).limit(1)).first()
        if nxt is not None:
            nxt.on_path = True
    elif new == GoalStatus.ACTIVE:
        from app.services.goal_paths import adopt_if_none
        adopt_if_none(db, player.id, g)
    g.version += 1
    if new in (GoalStatus.DORMANT, GoalStatus.ABANDONED, GoalStatus.ARCHIVED):
        # release its open quests: nothing is owed once a goal is parked
        for q in db.scalars(select(m.Quest).where(m.Quest.goal_id == g.id, m.Quest.status == "planned")):
            q.scheduled_date = None
    log_decision(db, player.id, code=f"goal_{new.value}", source="user", attribute=g.attribute,
                 title=f"{g.title}: {new.value}", ref_type="goal", ref_id=g.id)
    emit(db, player.id, "goal.status", "goal", g.id, {"status": new.value})
    return goal_dict(db, g)


def reorder(db: Session, player: m.Player, ids: list[str]) -> list[dict]:
    goals = {str(g.id): g for g in db.scalars(select(m.Goal).where(m.Goal.player_id == player.id))}
    if set(ids) - set(goals):
        raise ApiError(404, "not_found", "Main quest not found.")
    for i, gid in enumerate(ids):
        goals[gid].position = i
    emit(db, player.id, "goal.reordered", "goal")
    return list_goals(db, player, None, None)


def add_milestone(db: Session, player: m.Player, goal_id: str, title: str, minutes: int | None = None) -> dict:
    g = owned(db, m.Goal, goal_id, player.id, "Main quest")
    if not title.strip():
        raise ApiError(400, "invalid_title", "Give the milestone a title.")
    pos = max((ms.position for ms in g.milestones), default=-1) + 1
    g.milestones.append(m.Milestone(player_id=player.id, title=title.strip()[:160], position=pos, estimated_minutes=minutes))
    g.version += 1
    db.flush()
    emit(db, player.id, "milestone.created", "goal", g.id)
    return goal_dict(db, g)


def update_milestone(db: Session, player: m.Player, milestone_id: str, title: str | None, done: bool | None,
                     minutes: int | None = None) -> dict:
    ms = owned(db, m.Milestone, milestone_id, player.id, "Milestone")
    g = db.get(m.Goal, ms.goal_id)
    now, day = utcnow(), local_date(player.timezone)
    if title is not None and title.strip():
        ms.title = title.strip()[:160]
    if minutes is not None:
        ms.estimated_minutes = minutes
    if done is True and ms.done_at is None:
        ms.done_at = now
        prog.try_bonus(db, player.id, "milestone", str(ms.id), attribute=g.attribute, at=now, day=day)
        prog.recompute(db, player, day, {g.attribute})
        log_decision(db, player.id, code="milestone_done", source="user", attribute=g.attribute,
                     title=f"Milestone reached: {ms.title}", ref_type="goal", ref_id=g.id)
    elif done is False:
        ms.done_at = None
    g.version += 1
    emit(db, player.id, "milestone.updated", "goal", g.id)
    return goal_dict(db, g)


def delete_milestone(db: Session, player: m.Player, milestone_id: str) -> dict:
    ms = owned(db, m.Milestone, milestone_id, player.id, "Milestone")
    g = db.get(m.Goal, ms.goal_id)
    g.milestones.remove(ms)
    g.version += 1
    db.flush()
    emit(db, player.id, "milestone.deleted", "goal", g.id)
    return goal_dict(db, g)


def get_goal(db: Session, player: m.Player, goal_id: str) -> dict:
    return goal_dict(db, owned(db, m.Goal, goal_id, player.id, "Main quest"))


__all__ = ["uuid"]
