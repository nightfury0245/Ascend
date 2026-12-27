"""Six lanes: the one-time upgrade screen, moving a skill between lanes (with undo), and offers the Player answers."""
from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError, Conflict
from app.core.timeutil import local_date, started_on, utcnow
from app.db import models as m
from app.domain import lane_check as lc
from app.domain import lane_suggest
from app.domain import progression as pg
from app.domain.catalogue import ATTRIBUTES
from app.domain.enums import LANES, STRENGTH, AttributeKey
from app.services import progression as prog
from app.services.common import emit, log_decision, owned
from app.services.players import priorities, set_priority

UNDO_DAYS = 30


def lane_name(key: str) -> str:
    return ATTRIBUTES[AttributeKey(key)].name


# ---------------------------------------------------------------- upgrade screen and offers

def _pending(db: Session, player: m.Player, kind: str) -> list[m.LaneSuggestion]:
    S = m.LaneSuggestion
    return list(db.scalars(select(S).where(S.player_id == player.id, S.kind == kind, S.status == "pending").order_by(S.created_at, S.id)))


def _body_note(db: Session, player: m.Player) -> dict | None:
    """Why Body's level is higher than Workout's or Health's was (UPG-04)."""
    row = db.get(m.LaneArchive, (player.id, "attribute_progress"))
    if row is None:
        return None
    old = {r["attribute"]: pg.attribute_level(r["xp"], prog.prog_cfg()).level for r in row.rows if r["attribute"] in ("workout", "health")}
    ap = db.get(m.AttributeProgress, (player.id, "body"))
    if not old or ap is None or ap.level <= max(old.values()):
        return None
    return {"old_levels": {"workout": old.get("workout", 1), "health": old.get("health", 1)}, "new_level": ap.level}


def upgrade_view(db: Session, player: m.Player) -> dict | None:
    offers = []
    for s in _pending(db, player, "refile"):
        sk = db.get(m.Skill, s.skill_id)
        offers.append({"id": str(s.id), "kind": "refile", "skill_id": str(sk.id), "skill_name": sk.name, "state": sk.verified_state,
                       "from": sk.attribute, "to": s.proposal["to"], "reason": s.reason,
                       "quests": db.scalar(select(func.count()).select_from(m.Quest).where(m.Quest.skill_id == sk.id)) or 0})
    show = player.lanes_upgrade_seen_at is None
    if not show and not offers:
        return None
    return {"show_explainer": show, "offers": offers, "body_note": _body_note(db, player)}


def seen(db: Session, player: m.Player) -> None:
    player.lanes_upgrade_seen_at = player.lanes_upgrade_seen_at or utcnow()


def suggestions_view(db: Session, player: m.Player) -> list[dict]:
    return [{"id": str(s.id), "kind": "priority", "attribute": s.attribute, "name": lane_name(s.attribute),
             "from_priority": s.proposal["from_priority"], "to_priority": s.proposal["to_priority"],
             "from_strength": STRENGTH[s.proposal["from_priority"]], "to_strength": STRENGTH[s.proposal["to_priority"]], "reason": s.reason}
            for s in _pending(db, player, "priority")]


def answer(db: Session, player: m.Player, suggestion_id: str, accept: bool) -> dict:
    s = owned(db, m.LaneSuggestion, suggestion_id, player.id, "Suggestion", lock=True)
    want = "accepted" if accept else "dismissed"
    if s.status != "pending":
        if s.status == want:
            return {"status": s.status}                      # a retried tap changes nothing
        raise ApiError(409, "already_answered", "You already answered this one.")
    s.status, s.answered_at = want, utcnow()
    if not accept:
        if s.kind == "priority":
            s.snooze_until = local_date(player.timezone) + timedelta(days=lc.SNOOZE_DAYS)
        return {"status": s.status}
    if s.kind == "refile":
        return {"status": s.status} | move(db, player, str(s.skill_id), s.proposal["to"], source="refile")
    set_priority(db, player, s.attribute, s.proposal["to_priority"], why=s.reason.split(" Turn it")[0])
    return {"status": s.status}


# ---------------------------------------------------------------- moving a skill

def _lock(db: Session, player: m.Player) -> None:
    db.refresh(player, with_for_update=True)


def _free_key(db: Session, player_id: uuid.UUID, lane: str, key: str, suffix: str) -> str:
    base, new, n = f"{key}_{suffix}"[:60], key, 1
    while db.scalar(select(m.Skill.id).where(m.Skill.player_id == player_id, m.Skill.attribute == lane, m.Skill.key == new)):
        new, n = (base if n == 1 else f"{base[:57]}_{n}"), n + 1
    return new


def move(db: Session, player: m.Player, skill_id: str, to: str, source: str = "player") -> dict:
    """Move a skill with its specialisations, quests, goals, evidence and XP. Everything touched is recorded, so undo is exact."""
    _lock(db, player)
    skill = owned(db, m.Skill, skill_id, player.id, "Skill", lock=True)
    if to not in LANES:
        raise ApiError(400, "invalid_attribute", "Choose one of the six lanes.")
    if skill.parent_id is not None:
        raise ApiError(400, "invalid_skill", "A specialisation moves with the skill it belongs to.")
    old = skill.attribute
    if to == old:
        raise ApiError(400, "same_lane", f"{skill.name} is already in {lane_name(to)}.")
    group = [skill, *db.scalars(select(m.Skill).where(m.Skill.parent_id == skill.id))]
    ids = [s.id for s in group]
    keys = {}
    for s in group:
        new = _free_key(db, player.id, to, s.key, old)
        if new != s.key:
            keys[str(s.id)] = s.key
        s.key, s.attribute = new, to
        db.flush()
    goal_ids = list(db.scalars(select(m.Goal.id).where(m.Goal.player_id == player.id, m.Goal.skill_id.in_(ids), m.Goal.attribute == old)))
    also = {}
    for g in db.scalars(select(m.Goal).where(m.Goal.id.in_(goal_ids))):
        g.attribute = to
        if to in g.also_builds:
            also[str(g.id)] = list(g.also_builds)
            g.also_builds = [a for a in g.also_builds if a != to]
    Q = m.Quest
    quests = db.scalars(select(Q).where(Q.player_id == player.id, Q.attribute == old,
                                        or_(Q.skill_id.in_(ids), Q.skill_id.is_(None) & Q.goal_id.in_(goal_ids)))).all()
    touches = {str(q.id): q.touches for q in quests if q.touches == to}
    for q in quests:
        q.touches = None if q.touches == to else q.touches
    db.flush()
    quest_ids = [q.id for q in quests]
    X = m.XpLedger
    xp_ids = list(db.scalars(select(X.id).where(X.player_id == player.id, X.attribute == old, or_(X.skill_id.in_(ids), X.quest_id.in_(quest_ids)))))
    evidence_ids = list(db.scalars(select(m.Evidence.id).where(m.Evidence.skill_id.in_(ids))))   # evidence follows its skill
    for model, found in ((Q, quest_ids), (X, xp_ids)):
        if found:
            db.execute(update(model).where(model.id.in_(found)).values(attribute=to))
    db.flush()
    row = m.LaneMove(player_id=player.id, skill_id=skill.id, from_attribute=old, to_attribute=to, source=source, affected={
        "skill_ids": [str(i) for i in ids], "goal_ids": [str(i) for i in goal_ids], "quest_ids": [str(i) for i in quest_ids],
        "xp_ids": xp_ids, "evidence_ids": [str(i) for i in evidence_ids], "old_key": keys, "touches": touches, "also_builds": also})
    db.add(row)
    db.flush()
    db.expire_all()
    db.refresh(player)
    prog.recompute(db, player, local_date(player.timezone), {old, to})
    log_decision(db, player.id, code="skill_moved", source="user", attribute=to, title=f"{skill.name} moved to {lane_name(to)}",
                 change=f"{lane_name(old)} → {lane_name(to)}", reasons=["Your choice"], expected="Its quests, goals and XP moved with it",
                 ref_type="skill", ref_id=skill.id)
    emit(db, player.id, "skill.moved", "skill", skill.id, {"to": to})
    return move_view(row, skill.name) | {"recomputed": [old, to]}


def move_view(row: m.LaneMove, name: str) -> dict:
    return {"move_id": str(row.id), "skill_id": str(row.skill_id), "skill_name": name, "from": row.from_attribute, "to": row.to_attribute,
            "moved_at": row.moved_at.isoformat()}


def recent_moves(db: Session, player: m.Player, lane: str) -> list[dict]:
    """Moves into this lane that can still be undone, newest first, one per skill."""
    M = m.LaneMove
    rows = db.scalars(select(M).where(M.player_id == player.id, M.undone_at.is_(None), M.skill_id.is_not(None),
                                      M.moved_at >= utcnow() - timedelta(days=UNDO_DAYS)).order_by(M.moved_at.desc())).all()
    latest: dict = {}
    for r in rows:
        latest.setdefault(r.skill_id, r)
    return [move_view(r, db.get(m.Skill, r.skill_id).name) for r in latest.values() if r.to_attribute == lane]


def undo(db: Session, player: m.Player, move_id: str) -> dict:
    _lock(db, player)
    row = owned(db, m.LaneMove, move_id, player.id, "Move", lock=True)
    M = m.LaneMove
    if row.undone_at is not None:
        return {"undone": True, "to": row.from_attribute}
    if row.moved_at < utcnow() - timedelta(days=UNDO_DAYS):
        raise ApiError(409, "move_expired", "This move is more than 30 days old. You can still move the skill again.")
    later = db.scalar(select(M.id).where(M.player_id == player.id, M.skill_id == row.skill_id, M.undone_at.is_(None),
                                         M.moved_at > row.moved_at).limit(1))
    if later or row.skill_id is None:
        raise Conflict("This skill has moved again since. Undo the latest move first.", code="move_superseded")
    a, old, new = row.affected, row.from_attribute, row.to_attribute
    uid = lambda k: [uuid.UUID(x) for x in a[k]]  # noqa: E731
    skills = db.scalars(select(m.Skill).where(m.Skill.id.in_(uid("skill_ids")))).all()
    # specialisations added since the move go back with their skill
    skills += [s for s in db.scalars(select(m.Skill).where(m.Skill.parent_id == row.skill_id)) if s not in skills]
    for s in skills:
        s.key = _free_key(db, player.id, old, a["old_key"].get(str(s.id), s.key), new)
        s.attribute = old
        db.flush()
    ids = [s.id for s in skills]
    Q, X = m.Quest, m.XpLedger
    # work done under this skill since the move goes back too: a skill and its record always share a lane
    db.execute(update(Q).where(Q.player_id == player.id, Q.attribute == new, or_(Q.id.in_(uid("quest_ids")), Q.skill_id.in_(ids)), Q.touches == old).values(touches=None))
    db.execute(update(Q).where(Q.player_id == player.id, Q.attribute == new, or_(Q.id.in_(uid("quest_ids")), Q.skill_id.in_(ids))).values(attribute=old))
    db.execute(update(m.Goal).where(m.Goal.player_id == player.id, or_(m.Goal.id.in_(uid("goal_ids")), m.Goal.skill_id.in_(ids)), m.Goal.attribute == new).values(attribute=old))
    db.execute(update(X).where(X.player_id == player.id, X.attribute == new, or_(X.id.in_(a["xp_ids"]), X.skill_id.in_(ids))).values(attribute=old))
    for qid, lane in a["touches"].items():
        db.execute(update(Q).where(Q.id == uuid.UUID(qid), Q.attribute != lane).values(touches=lane))
    for gid, builds in a["also_builds"].items():
        db.execute(update(m.Goal).where(m.Goal.id == uuid.UUID(gid)).values(also_builds=builds))
    row.undone_at = utcnow()
    db.flush()
    db.expire_all()
    db.refresh(player)
    prog.recompute(db, player, local_date(player.timezone), {old, new})
    name = db.get(m.Skill, row.skill_id).name
    log_decision(db, player.id, code="skill_move_undone", source="user", attribute=old, title=f"{name} is back in {lane_name(old)}",
                 change=f"{lane_name(new)} → {lane_name(old)}", reasons=["Your choice"], ref_type="skill", ref_id=row.skill_id)
    emit(db, player.id, "skill.moved", "skill", row.skill_id, {"to": old})
    return {"undone": True, "to": old}


# ---------------------------------------------------------------- weekly lane check (ADAPT-01)

def weekly_check(db: Session, player: m.Player, today: date) -> None:
    from app.services.returning import on_break
    S, F, Q = m.LaneSuggestion, m.QuestFeedback, m.Quest
    since = today - timedelta(days=lc.WINDOW_DAYS)
    prio = priorities(db, player.id)
    cleared = dict(db.execute(select(Q.attribute, func.count()).join(F, F.quest_id == Q.id).where(
        F.player_id == player.id, F.outcome == "cleared", F.local_date > since, F.local_date <= today).group_by(Q.attribute)).all())
    start = utcnow() - timedelta(days=lc.WINDOW_DAYS)
    created: dict[str, int] = {}
    for model, extra in ((Q, Q.source == "user"), (m.Skill, m.Skill.is_custom.is_(True))):
        for k, n in db.execute(select(model.attribute, func.count()).where(model.player_id == player.id, extra, model.created_at >= start)
                               .group_by(model.attribute)):
            created[k] = created.get(k, 0) + n
    for old in _pending(db, player, "priority"):           # an offer the strength has already overtaken
        if prio.get(old.attribute) != old.proposal["from_priority"]:
            old.status, old.answered_at = "dismissed", utcnow()
    db.flush()
    blocked = set(db.scalars(select(S.attribute).where(S.player_id == player.id, S.kind == "priority",
                                                       (S.status == "pending") | (S.snooze_until > today))))
    began = started_on(player) or today
    room = lc.MAX_PER_WEEK - len(_pending(db, player, "priority"))
    offers = lc.check([lc.LaneActivity(k, prio.get(k, "maintain"), cleared.get(k, 0), created.get(k, 0)) for k in LANES],
                      days_since_start=(today - began).days, on_break=on_break(db, player, today), blocked=blocked)[:max(0, room)]
    for o in offers:
        db.add(S(player_id=player.id, kind="priority", attribute=o.attribute, reason=o.reason, rule_version=lc.LANE_CHECK_VERSION,
                 proposal={"from_priority": o.from_priority, "to_priority": o.to_priority, "rule": o.rule}))
    if offers:
        log_decision(db, player.id, code="lane_check", source="planner", title="Your weekly lane check",
                     change="; ".join(f"{lane_name(o.attribute)}: {STRENGTH[o.from_priority]} → {STRENGTH[o.to_priority]}?" for o in offers),
                     reasons=[f"Quests cleared in {lc.WINDOW_DAYS} days: " + ", ".join(f"{lane_name(k)} {n}" for k, n in cleared.items()) if cleared
                              else "What you added this week", f"Rules {lc.LANE_CHECK_VERSION}"], expected="Nothing changes unless you say so")
    db.flush()


# ---------------------------------------------------------------- which lane? (LANE-03)

def suggest(db: Session, player: m.Player, settings: Settings, title: str) -> dict:
    hit = lane_suggest.suggest(title)
    lane, reason, source = (*hit, "rules") if hit else (None, "", "rules")
    if lane is None and player.planner_uses_profile:
        from app.ai.gateway import propose_lane
        lane = propose_lane(db, settings, player.id, title)
        reason, source = ("a good match for what you wrote", "strata") if lane else ("", "rules")
    if lane is None:
        lane, reason = lane_suggest.strongest(priorities(db, player.id)), "your strongest lane"
    key, S = lane_suggest.skill_for(title, lane), m.Skill
    skill = db.scalar(select(S).where(S.player_id == player.id, S.attribute == lane, S.key == key, S.archived_at.is_(None))) if key else None
    return {"attribute": lane, "reason": reason, "source": source, "skill": {"id": str(skill.id), "name": skill.name} if skill else None}
