"""Players: onboarding, profile, North Star, priorities, capacity, protected time, export, deletion."""
from __future__ import annotations

import re
import uuid
from datetime import date, time
from typing import Any

from sqlalchemy import delete, func, inspect, select, update
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.security import verify_password
from app.core.timeutil import local_date, utcnow, zone
from app.db import models as m
from app.domain.catalogue import ATTRIBUTES, CATALOGUE_VERSION, STARTER_TEMPLATES
from app.domain.enums import ATTRIBUTE_ORDER, STRENGTH, AttributeKey, Priority
from app.services.common import emit, log_decision

PRIORITIES = {p.value for p in Priority}
BLOCK_CATEGORIES = {"sleep", "work", "exercise", "relationship", "leisure", "other"}


def catalogue() -> dict:
    return {
        "catalogue_version": CATALOGUE_VERSION,
        "attributes": [{"key": a.value, "name": ATTRIBUTES[a].name, "epithet": ATTRIBUTES[a].epithet, "subtitle": ATTRIBUTES[a].epithet,
                        "groups": list(dict.fromkeys(s.group for s in ATTRIBUTES[a].skills if s.group)),
                        "color": ATTRIBUTES[a].color, "glyph": ATTRIBUTES[a].glyph,
                        "hostable_in": sorted(c.value for c in ATTRIBUTES[a].hostable_in),
                        "skills": [{"key": s.key, "name": s.name, "private": s.private, "sensitive": s.sensitive,
                                    "pattern_only": s.pattern_only, "group": s.group} for s in ATTRIBUTES[a].skills]}
                       for a in ATTRIBUTE_ORDER],
        "templates": [{"key": t.key, "attribute": t.attribute.value, "skill": t.skill, "kind": t.kind.value,
                       "title": t.title, "estimated_minutes": t.estimated_minutes} for t in STARTER_TEMPLATES],
    }


def validate_priorities(prios: dict[str, str]) -> None:
    if set(prios) != {a.value for a in AttributeKey}:
        raise ApiError(400, "invalid_priorities", "Set a strength for each of the six lanes.")
    if any(v not in PRIORITIES for v in prios.values()):
        raise ApiError(400, "invalid_priorities", "Strengths are focus, grow, maintain or dormant.")


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:50] or "skill"


def _block(player_id: uuid.UUID, b: dict) -> m.ProtectedBlock:
    if b["category"] not in BLOCK_CATEGORIES:
        raise ApiError(400, "invalid_block", "Unknown protected-time category.")
    days = b.get("days_of_week") or [0, 1, 2, 3, 4, 5, 6]
    if any(d not in range(7) for d in days):
        raise ApiError(400, "invalid_block", "Days of week are 0 (Monday) to 6 (Sunday).")
    if b["start_time"] == b["end_time"]:
        raise ApiError(400, "invalid_block", "A protected block needs a start and an end time.")
    return m.ProtectedBlock(player_id=player_id, label=b["label"].strip()[:40], category=b["category"],
                            start_time=b["start_time"], end_time=b["end_time"], days_of_week=sorted(set(days)),
                            active=b.get("active", True))


def complete_onboarding(db: Session, player: m.Player, data: dict) -> None:
    if player.onboarding_completed_at is not None:
        raise ApiError(409, "already_onboarded", "Onboarding is already complete. Edit settings instead.")
    zone(data["timezone"])
    ns = data.get("north_star") or {}
    statement, values = (ns.get("statement") or "").strip(), [v.strip() for v in ns.get("values") or [] if v.strip()]
    validate_priorities(data["priorities"])
    cap = data["capacity"]
    if cap["wake_time"] == cap["sleep_time"]:
        raise ApiError(400, "invalid_capacity", "Wake and sleep times can't be the same.")

    player.display_name = data["display_name"].strip()[:80]
    player.timezone = data["timezone"]
    if statement:          # optional: without one, Ascend drafts it after about a week of real quests
        db.add(m.NorthStar(player_id=player.id, statement=statement, values=values[:3], aspiration=(ns.get("aspiration") or "").strip() or None))
    for key, prio in data["priorities"].items():
        db.add(m.AttributeSetting(player_id=player.id, attribute=key, priority=prio))
    db.add(m.Capacity(player_id=player.id, weekday_minutes=cap["weekday_minutes"], weekend_minutes=cap["weekend_minutes"],
                      wake_time=cap["wake_time"], sleep_time=cap["sleep_time"],
                      preferred_window=cap.get("preferred_window", "evening")))
    for b in data.get("protected_blocks", []):
        db.add(_block(player.id, b))

    areas = {(a["attribute"], a["skill_key"]): a.get("claimed_state") for a in data.get("development_areas", [])}
    now = utcnow()
    skills: dict[tuple[str, str], m.Skill] = {}
    for attr in ATTRIBUTE_ORDER:
        for sd in ATTRIBUTES[attr].skills:
            chosen = (attr.value, sd.key) in areas
            s = m.Skill(player_id=player.id, attribute=attr.value, key=sd.key, name=sd.name, is_private=sd.private,
                        is_sensitive=sd.sensitive, pattern_only=sd.pattern_only,
                        awakened_at=now if (chosen or sd.pattern_only) else None,
                        claimed_state=areas.get((attr.value, sd.key)) if chosen else None)
            db.add(s)
            skills[(attr.value, sd.key)] = s
    unknown = set(areas) - set(skills)
    if unknown:
        raise ApiError(400, "invalid_skill", f"Unknown skill {sorted(unknown)[0][1]!r}.")
    db.flush()

    for g in data.get("goals", []):
        create_goal_record(db, player, g, skills)
    db.add(m.PlayerProgress(player_id=player.id))
    for attr in ATTRIBUTE_ORDER:
        db.add(m.AttributeProgress(player_id=player.id, attribute=attr.value))
    player.onboarding_completed_at = now
    player.lanes_upgrade_seen_at = now      # a new account starts on six lanes
    player.last_rollover_date = local_date(player.timezone)
    strong = [ATTRIBUTES[AttributeKey(k)].name for k, v in data["priorities"].items() if v == "focus"]
    log_decision(db, player.id, code="first_plan", title="Your System was created", source="user",
                 change=f"Focus time {cap['weekday_minutes']} min on weekdays, {cap['weekend_minutes']} min at weekends",
                 reasons=["From your onboarding answers", f"Strong: {', '.join(strong)}" if strong else "A little of everything"],
                 expected="Everything is a one-week try. Turn any lane up or down whenever you like")
    emit(db, player.id, "onboarding.completed", "player", player.id)


def create_goal_record(db: Session, player: m.Player, g: dict, skills: dict | None = None) -> m.Goal:
    attr = g["attribute"]
    if attr not in {a.value for a in AttributeKey}:
        raise ApiError(400, "invalid_attribute", "Unknown attribute.")
    skill_id = None
    if g.get("skill_key"):
        sk = (skills or {}).get((attr, g["skill_key"])) or db.scalars(
            select(m.Skill).where(m.Skill.player_id == player.id, m.Skill.attribute == attr, m.Skill.key == g["skill_key"])).first()
        if sk is None:
            raise ApiError(400, "invalid_skill", "That skill doesn't belong to this attribute.")
        if sk.awakened_at is None:
            sk.awakened_at = utcnow()
        skill_id = sk.id
        for name in g.get("specialisations", []) or []:
            name = name.strip()
            if name:
                db.add(m.Skill(player_id=player.id, attribute=attr, parent_id=sk.id, key=f"{sk.key}.{_slug(name)}",
                               name=name[:60], is_custom=True, awakened_at=utcnow()))
    elif g.get("skill_id"):
        sk = db.scalars(select(m.Skill).where(m.Skill.id == g["skill_id"], m.Skill.player_id == player.id)).first()
        if sk is None or sk.attribute != attr:
            raise ApiError(400, "invalid_skill", "That skill doesn't belong to this attribute.")
        skill_id = sk.id
    also = [a for a in g.get("also_builds", []) if a != attr]
    if any(a not in {x.value for x in AttributeKey} for a in also):
        raise ApiError(400, "invalid_attribute", "Unknown attribute in also_builds.")
    position = db.scalar(select(func.coalesce(func.max(m.Goal.position), -1)).where(m.Goal.player_id == player.id)) + 1
    goal = m.Goal(player_id=player.id, title=g["title"].strip()[:160], description=g.get("description"), why=g.get("why"),
                  serves_value=g.get("serves_value"), attribute=attr, also_builds=also, skill_id=skill_id,
                  status=g.get("status", "active"), priority=g.get("priority", "medium"), target_date=g.get("target_date"),
                  position=position, has_finish=g.get("has_finish", True))
    minutes = g.get("milestone_minutes") or []
    for i, title in enumerate(g.get("milestones", []) or []):
        if title.strip():
            goal.milestones.append(m.Milestone(player_id=player.id, title=title.strip()[:160], position=i,
                                               estimated_minutes=minutes[i] if i < len(minutes) else None))
    db.add(goal)
    from app.services.goal_paths import adopt_if_none
    adopt_if_none(db, player.id, goal)
    db.flush()
    return goal


# ---------------------------------------------------------------- profile & settings

def update_profile(db: Session, player: m.Player, display_name: str | None, timezone: str | None, title: str | None,
                   *, planner_uses_profile: bool | None = None, notice_seen: bool = False, **switches: bool | None) -> None:
    for name in ("shape_quests", "quiet_lines", "mind_ai"):
        if switches.get(name) is not None:
            setattr(player, name, switches[name])
    if display_name is not None:
        player.display_name = display_name.strip()[:80]
    if timezone is not None:
        zone(timezone)
        player.timezone = timezone
    if title is not None:
        player.title = title.strip()[:80]
    if planner_uses_profile is not None:
        player.planner_uses_profile = planner_uses_profile
    if notice_seen and player.planning_notice_seen_at is None:
        from app.services.activation import record_server
        player.planning_notice_seen_at = utcnow()
        record_server(db, player, "setup.notice_dismissed", "status", context={"entry_point": "planning_notice"})
    emit(db, player.id, "player.updated", "player", player.id)


def get_north_star(db: Session, player: m.Player) -> dict | None:
    ns = db.get(m.NorthStar, player.id)
    return None if ns is None else {"statement": ns.statement, "values": ns.values, "aspiration": ns.aspiration}


def put_north_star(db: Session, player: m.Player, statement: str, values: list[str] | None, aspiration: str | None) -> dict | None:
    """Change it, or clear it with an empty statement. It is never scored."""
    statement = statement.strip()
    ns = db.get(m.NorthStar, player.id)
    if not statement:
        if ns is not None:
            db.delete(ns)
            db.flush()
        player.north_star_confirmed_at = None
        emit(db, player.id, "north_star.updated", "player", player.id)
        return None
    values = [v.strip() for v in values if v.strip()] if values is not None else (list(ns.values) if ns else [])
    if len(values) > 3:
        raise ApiError(400, "invalid_north_star", "Choose up to three values.")
    ns = ns or m.NorthStar(player_id=player.id, statement="", values=[])
    ns.statement, ns.values, ns.aspiration = statement, values, (aspiration or "").strip() or None
    player.north_star_confirmed_at = utcnow()
    db.add(ns)
    db.flush()
    log_decision(db, player.id, code="north_star", title="North Star updated", source="user", change=statement[:200], reasons=["Your words"])
    emit(db, player.id, "north_star.updated", "player", player.id)
    return get_north_star(db, player)


def north_star_later(db: Session, player: m.Player) -> None:
    from datetime import timedelta
    from app.domain.north_star_draft import LATER_DAYS
    player.north_star_later = local_date(player.timezone) + timedelta(days=LATER_DAYS)


def priorities(db: Session, player_id: uuid.UUID) -> dict[str, str]:
    rows = db.scalars(select(m.AttributeSetting).where(m.AttributeSetting.player_id == player_id))
    return {r.attribute: r.priority for r in rows}


def set_priority(db: Session, player: m.Player, attribute: str, priority: str, why: str = "Your choice") -> None:
    current = priorities(db, player.id)
    if attribute not in current:
        raise ApiError(404, "not_found", "Attribute not found.")
    if priority not in PRIORITIES:
        raise ApiError(400, "invalid_priority", "Strengths are focus, grow, maintain or dormant.")
    old = current[attribute]
    if old == priority:
        return
    current[attribute] = priority
    validate_priorities(current)
    row = db.get(m.AttributeSetting, (player.id, attribute))
    row.priority = priority
    name = ATTRIBUTES[AttributeKey(attribute)].name
    expected = {"dormant": "No quests for now. Everything you’ve built stays.",
                "focus": f"{name} gets the biggest share of your week."}.get(priority, f"{name}’s share of your week changes from the next plan.")
    log_decision(db, player.id, code="priority_changed", title=f"You set {name} to {STRENGTH[priority]}", source="user",
                 attribute=attribute, change=f"{STRENGTH[old]} → {STRENGTH[priority]}", reasons=[why], expected=expected)
    from app.services.return_paths import on_strength
    on_strength(db, player, attribute, priority)
    emit(db, player.id, "attribute.priority", "attribute", attribute, {"priority": priority})


def get_capacity(db: Session, player: m.Player) -> dict:
    c = db.get(m.Capacity, player.id)
    if c is None:
        raise ApiError(409, "onboarding_required", "Finish setting up your Player first.")
    return {"weekday_minutes": c.weekday_minutes, "weekend_minutes": c.weekend_minutes,
            "wake_time": c.wake_time.strftime("%H:%M"), "sleep_time": c.sleep_time.strftime("%H:%M"),
            "preferred_window": c.preferred_window}


def put_capacity(db: Session, player: m.Player, data: dict) -> dict:
    c = db.get(m.Capacity, player.id)
    if c is None:
        raise ApiError(409, "onboarding_required", "Finish setting up your Player first.")
    if data["wake_time"] == data["sleep_time"]:
        raise ApiError(400, "invalid_capacity", "Wake and sleep times can't be the same.")
    for k in ("weekday_minutes", "weekend_minutes", "wake_time", "sleep_time", "preferred_window"):
        setattr(c, k, data[k])
    log_decision(db, player.id, code="capacity_changed", title="Capacity updated", source="user",
                 change=f"{data['weekday_minutes']} min weekdays, {data['weekend_minutes']} min weekends")
    emit(db, player.id, "capacity.updated", "player", player.id)
    return get_capacity(db, player)


def block_dict(b: m.ProtectedBlock) -> dict:
    return {"id": str(b.id), "label": b.label, "category": b.category, "start_time": b.start_time.strftime("%H:%M"),
            "end_time": b.end_time.strftime("%H:%M"), "days_of_week": b.days_of_week, "active": b.active}


def list_blocks(db: Session, player: m.Player) -> list[dict]:
    rows = db.scalars(select(m.ProtectedBlock).where(m.ProtectedBlock.player_id == player.id).order_by(m.ProtectedBlock.start_time))
    return [block_dict(b) for b in rows]


def add_block(db: Session, player: m.Player, data: dict) -> dict:
    b = _block(player.id, data)
    db.add(b)
    db.flush()
    emit(db, player.id, "block.created", "block", b.id)
    return block_dict(b)


def update_block(db: Session, player: m.Player, block_id: uuid.UUID, data: dict) -> dict:
    b = db.scalars(select(m.ProtectedBlock).where(m.ProtectedBlock.id == block_id, m.ProtectedBlock.player_id == player.id)).first()
    if b is None:
        raise ApiError(404, "not_found", "Protected block not found.")
    merged = block_dict(b) | {k: v for k, v in data.items() if v is not None}
    for k in ("start_time", "end_time"):
        if isinstance(merged[k], str):
            merged[k] = time.fromisoformat(merged[k])
    fresh = _block(player.id, merged)
    for k in ("label", "category", "start_time", "end_time", "days_of_week", "active"):
        setattr(b, k, getattr(fresh, k))
    emit(db, player.id, "block.updated", "block", b.id)
    return block_dict(b)


def delete_block(db: Session, player: m.Player, block_id: uuid.UUID) -> None:
    n = db.execute(delete(m.ProtectedBlock).where(m.ProtectedBlock.id == block_id, m.ProtectedBlock.player_id == player.id)).rowcount
    if not n:
        raise ApiError(404, "not_found", "Protected block not found.")
    emit(db, player.id, "block.deleted", "block", block_id)


# ---------------------------------------------------------------- data ownership

_EXPORT_SKIP = {"sessions", "idempotency_keys"}   # invites have no player_id column and hold only the founders' note


def _row(obj: Any) -> dict:
    out = {}
    for col in inspect(obj).mapper.column_attrs:
        if col.key in ("password_hash", "refresh_token_hash", "previous_token_hash"):
            continue
        v = getattr(obj, col.key)
        out[col.key] = v.isoformat() if isinstance(v, (date, time)) or hasattr(v, "isoformat") else (str(v) if isinstance(v, uuid.UUID) else v)
    return out


def _no_keys(questions: list[dict]) -> list[dict]:
    return [{k: v for k, v in q.items() if k not in ("correct_index", "explanation")} for q in questions]


def export(db: Session, player: m.Player) -> dict:
    data: dict[str, Any] = {"format": "ascend-export", "version": 1, "exported_at": utcnow().isoformat(),
                            "player": _row(player)}
    for mapper in m.Base.registry.mappers:
        cls = mapper.class_
        table = cls.__tablename__
        if table in _EXPORT_SKIP or cls is m.Player or not hasattr(cls, "player_id"):
            continue
        rows = db.scalars(select(cls).where(cls.player_id == player.id)).all()
        data[table] = [_row(r) for r in rows]
        if cls is m.PracticeSession:
            for item in data[table]:
                item["questions"] = _no_keys(item["questions"])
        if cls is m.QuestBuild:
            for item in data[table]:
                if item["style"] == "battle" and item["content"]:
                    item["content"] = {**item["content"], "questions": _no_keys(item["content"]["questions"])}
    return data


def delete_account(db: Session, player: m.Player, password: str) -> None:
    if not verify_password(password, player.password_hash):
        raise ApiError(400, "invalid_credentials", "Your password is incorrect.")
    db.execute(update(m.Invite).where(m.Invite.used_by == player.id).values(label=""))     # the note of who it was for goes too
    db.execute(delete(m.Player).where(m.Player.id == player.id))
