"""Attributes and skills: trees, detail, customisation, manual evidence."""
from __future__ import annotations

import math
import uuid
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.timeutil import local_date, utcnow
from app.db import models as m
from app.domain.catalogue import ATTRIBUTES
from app.domain.enums import ATTRIBUTE_ORDER, STRENGTH, AttributeKey
from app.services import progression as prog
from app.services.common import emit, log_decision, owned
from app.services.players import _slug

STATE_HINTS = ["", "You know what it involves", "You are trying it out",
               "You do it with some regularity", "You can rely on it", "You have shown it when it counted",
               "Others could learn it from you"]


GROUPS = {(a.value, s.key): s.group for a, d in ATTRIBUTES.items() for s in d.skills if s.group}


def life_reach(level: int) -> float:
    """How far a lane's point sits on the life chart (UI-01). Each lane is measured against its own level only."""
    return round(0.30 + 0.70 * min(1.0, math.log(max(1, level)) / math.log(60)), 4)


def skill_dict(db: Session, s: m.Skill, now: datetime, detail: bool = False) -> dict:
    d = {"id": str(s.id), "attribute": s.attribute, "parent_id": str(s.parent_id) if s.parent_id else None, "key": s.key,
         "name": s.name, "group": GROUPS.get((s.attribute, s.key), ""), "state": s.verified_state, "state_name": prog.STATE_NAMES[s.verified_state],
         "claimed_state": s.claimed_state, "undiscovered": s.awakened_at is None, "archived": s.archived_at is not None,
         "private": s.is_private, "sensitive": s.is_sensitive, "pattern_only": s.pattern_only, "custom": s.is_custom,
         "difficulty": s.current_difficulty, "estimate_ratio": s.estimate_ratio,
         "verified": s.verified_state > 0, "next_rule": None if s.is_private and not detail else prog.next_rule(db, s, now)}
    if detail:
        ev = prog.skill_evidence(db, s)[:50]
        d["evidence"] = [{"id": str(e.id), "kind": e.kind, "date": e.local_date.isoformat(), "outcome": e.outcome,
                          "difficulty": e.difficulty, "help": e.help, "note": e.note, "verified": e.verified,
                          "skill_id": str(e.skill_id)} for e in ev]
        d["history"] = [{"from": prog.STATE_NAMES[h.from_state], "to": prog.STATE_NAMES[h.to_state],
                         "at": h.occurred_at.isoformat(), "reason": h.reason}
                        for h in db.scalars(select(m.SkillStateHistory).where(m.SkillStateHistory.skill_id == s.id)
                                            .order_by(m.SkillStateHistory.occurred_at.desc()))]
        d["ladder"] = [{"state": i, "name": prog.STATE_NAMES[i], "hint": STATE_HINTS[i]} for i in range(7)]
        d["children"] = [skill_dict(db, c, now) for c in children(db, s)]
    return d


def children(db: Session, s: m.Skill) -> list[m.Skill]:
    return list(db.scalars(select(m.Skill).where(m.Skill.parent_id == s.id, m.Skill.archived_at.is_(None)).order_by(m.Skill.created_at)))


def tree(db: Session, player: m.Player, attribute: str) -> list[dict]:
    now = utcnow()
    tops = db.scalars(select(m.Skill).where(m.Skill.player_id == player.id, m.Skill.attribute == attribute,
                                            m.Skill.parent_id.is_(None), m.Skill.archived_at.is_(None)).order_by(m.Skill.created_at))
    out = []
    for s in tops:
        d = skill_dict(db, s, now)
        d["children"] = [skill_dict(db, c, now) for c in children(db, s)]
        d["near"] = any((c["next_rule"] or {}).get("fraction", 0) >= 0.8 for c in d["children"]) or \
            (d["next_rule"] or {}).get("fraction", 0) >= 0.8
        out.append(d)
    return out


def get_skill(db: Session, player: m.Player, skill_id: str) -> dict:
    return skill_dict(db, owned(db, m.Skill, skill_id, player.id, "Skill"), utcnow(), detail=True)


def create_skill(db: Session, player: m.Player, attribute: str, name: str, parent_id: str | None) -> dict:
    if attribute not in {a.value for a in AttributeKey}:
        raise ApiError(400, "invalid_attribute", "Unknown attribute.")
    name = name.strip()
    if not 2 <= len(name) <= 60:
        raise ApiError(400, "invalid_name", "Skill names are 2 to 60 characters.")
    parent = None
    if parent_id:
        parent = owned(db, m.Skill, parent_id, player.id, "Parent skill")
        if parent.attribute != attribute or parent.parent_id is not None:
            raise ApiError(400, "invalid_parent", "Specialisations sit directly under a skill of the same lane.")
        if parent.pattern_only:
            raise ApiError(400, "invalid_parent", f"{parent.name} grows from patterns, so it has no specialisations.")
    key = f"{parent.key}.{_slug(name)}" if parent else f"custom.{_slug(name)}"
    if db.scalar(select(m.Skill.id).where(m.Skill.player_id == player.id, m.Skill.attribute == attribute, m.Skill.key == key)):
        raise ApiError(409, "duplicate_skill", "You already have a skill with that name here.")
    s = m.Skill(player_id=player.id, attribute=attribute, parent_id=parent.id if parent else None, key=key, name=name,
                is_custom=True, awakened_at=utcnow())
    if parent and parent.awakened_at is None:
        parent.awakened_at = utcnow()
    db.add(s)
    db.flush()
    emit(db, player.id, "skill.created", "skill", s.id)
    return skill_dict(db, s, utcnow())


def update_skill(db: Session, player: m.Player, skill_id: str, data: dict) -> dict:
    s = owned(db, m.Skill, skill_id, player.id, "Skill")
    if data.get("name") is not None:
        name = data["name"].strip()
        if not 2 <= len(name) <= 60:
            raise ApiError(400, "invalid_name", "Skill names are 2 to 60 characters.")
        s.name = name
    if data.get("awakened") is not None:
        if data["awakened"] and s.awakened_at is None:
            s.awakened_at = utcnow()
            log_decision(db, player.id, code="skill_awakened", source="user", attribute=s.attribute,
                         title=f"{s.name} awakened", expected="The System may now suggest quests for it")
        elif not data["awakened"] and s.awakened_at is not None:
            if s.verified_state > 0:
                raise ApiError(409, "has_evidence", "This skill has evidence, so it can't go back to Undiscovered. Archive it instead.")
            s.awakened_at = None
    if data.get("archived") is not None:
        if data["archived"] and not s.is_custom:
            raise ApiError(400, "not_custom", "Built-in skills can be left Undiscovered but not archived.")
        s.archived_at = utcnow() if data["archived"] else None
    if data.get("private") is not None:
        s.is_private = bool(data["private"])
    if "claimed_state" in data and data["claimed_state"] is not None:
        if not 0 <= data["claimed_state"] <= 6:
            raise ApiError(400, "invalid_state", "Claimed state is 0 to 6.")
        s.claimed_state = data["claimed_state"]
    prog.recompute(db, player, local_date(player.timezone), {s.attribute})
    emit(db, player.id, "skill.updated", "skill", s.id)
    return skill_dict(db, s, utcnow(), detail=True)


def add_manual_evidence(db: Session, player: m.Player, skill_id: str, kind: str, note: str, outcome: str,
                        difficulty: int) -> dict:
    s = owned(db, m.Skill, skill_id, player.id, "Skill")
    if kind not in ("measurement", "reflection", "proof"):
        raise ApiError(400, "invalid_kind", "Manual evidence is a measurement, a reflection or a proof.")
    if s.pattern_only:
        raise ApiError(400, "pattern_only", f"{s.name} grows from patterns in how you play, not from entries.")
    note = (note or "").strip()
    if len(note) < (20 if kind == "proof" else 3):
        raise ApiError(400, "invalid_note", "Describe the evidence. Proofs need at least 20 characters.")
    if not 1 <= difficulty <= 5:
        raise ApiError(400, "invalid_difficulty", "Difficulty is 1 to 5.")
    now, day = utcnow(), local_date(player.timezone)
    e = m.Evidence(player_id=player.id, skill_id=s.id, kind=kind, occurred_at=now, local_date=day, outcome=outcome,
                   difficulty=difficulty, verified=True, note=note[:2000], idempotency_key=f"manual:{uuid.uuid4()}")
    if s.awakened_at is None:
        s.awakened_at = now
    db.add(e)
    db.flush()
    changes = prog.advance_skill(db, player, s, now, day)
    progress = prog.recompute(db, player, day, {s.attribute})
    emit(db, player.id, "evidence.created", "evidence", e.id)
    return {"evidence_id": str(e.id), "skill_changes": changes, "progress": progress}


def attributes_overview(db: Session, player: m.Player) -> list[dict]:
    from app.services.planning import weekly_targets
    from app.services.players import priorities
    targets = weekly_targets(db, player)
    prios = priorities(db, player.id)
    today = local_date(player.timezone)
    rows = {a.attribute: a for a in db.scalars(select(m.AttributeProgress).where(m.AttributeProgress.player_id == player.id))}
    week_ev = dict(db.execute(select(m.Skill.attribute, func.count()).select_from(m.Evidence).join(m.Skill, m.Skill.id == m.Evidence.skill_id)
                              .where(m.Evidence.player_id == player.id, m.Evidence.local_date >= today - timedelta(days=6),
                                     m.Skill.is_private.is_(False))
                              .group_by(m.Skill.attribute)).all())
    out = []
    for key in [a.value for a in ATTRIBUTE_ORDER]:
        a = ATTRIBUTES[AttributeKey(key)]
        r = rows.get(key)
        xp = r.xp if r else 0
        lvl = prog.pg.attribute_level(xp, prog.prog_cfg())
        last = r.last_evidence_date if r else None
        out.append({"key": key, "name": a.name, "epithet": a.epithet, "subtitle": a.epithet, "color": a.color, "glyph": a.glyph,
                    "priority": prios.get(key), "strength": STRENGTH[prios.get(key) or "maintain"], "weekly_target_minutes": targets.get(key, 0),
                    "reach": life_reach(lvl.level), "development": r.development_score if r else 0,
                    "level": lvl.level, "xp": {"total": xp, "into_level": lvl.xp_into_level, "for_next": lvl.xp_for_next},
                    "last_evidence": last.isoformat() if last else None,
                    "evidence_this_week": week_ev.get(key, 0)})
    return out
