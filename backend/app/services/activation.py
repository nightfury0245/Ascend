"""Act I: the first-session mission rail and the interaction ledger behind it."""
from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.timeutil import local_date, utcnow
from app.db import models as m
from app.domain import activation as act
from app.domain import scans as sc
from app.domain.catalogue import ACTIVATION_MISSIONS, ATTRIBUTES
from app.domain.enums import ATTRIBUTE_ORDER, AttributeKey
from app.services import quests as quests_svc
from app.services.players import priorities

PRIORITY_ORDER = {"focus": 0, "grow": 1, "maintain": 2}
LANE_NOTE = ("Complete real quests to build a lane. A zero means no evidence yet, not a shortfall. "
             "Workout and Health are separate: training and recovery move differently.")


def lanes_in_order(db: Session, player: m.Player) -> list[str]:
    """Non-dormant lanes, Focus first, then catalogue order."""
    prio = priorities(db, player.id)
    live = [a.value for a in ATTRIBUTE_ORDER if prio.get(a.value, "grow") != "dormant"]
    return sorted(live, key=lambda k: PRIORITY_ORDER.get(prio.get(k, "grow"), 3))


ACTIVE = ("planned", "in_progress", "paused")
SERVER_SESSIONS = uuid.UUID("6f1c2a7e-4b8d-4f0e-9a51-3c2d7e8b9a10")   # namespace: one server-side session per player


def _mission_lanes(order: list[str]) -> list[str]:
    return [k for k in order if AttributeKey(k) in ACTIVATION_MISSIONS]


def _quest_mission(q: m.Quest) -> dict:
    """A route's first real action (from a scan) shown as the Act I mission."""
    return {"lane": q.attribute, "lane_name": ATTRIBUTES[AttributeKey(q.attribute)].name, "title": q.title,
            "description": q.description or "", "why": "It's the first real action on the route you set.",
            "minutes": q.estimated_minutes, "minimum_minutes": q.minimum_minutes, "completion": q.expected_outcome or "",
            "criteria": list(q.completion_criteria or []),
            "fallback": "Do the first concrete part. Record a partial clear if the full criteria aren't met."}


def _scan_first(db: Session, player: m.Player, lead: str, quest: m.Quest | None) -> dict | None:
    """The lead Focus lane's scan card, while that lane is unscanned and no Act I quest is live."""
    if lead not in sc.LANES or (quest is not None and quest.status in ACTIVE + ("done",)):
        return None
    row = db.get(m.ScanDraft, (player.id, lead))
    if row is not None and row.status in ("completed", "skipped"):
        return None
    return {"lane": lead, "title": sc.SCAN_CTA[lead][0], "promise": sc.SCAN_CTA[lead][1],
            "status": row.status if row else "new"}


def _mission(lane: str) -> dict:
    mi = ACTIVATION_MISSIONS[AttributeKey(lane)]
    q = mi.quest
    return {"lane": lane, "lane_name": ATTRIBUTES[AttributeKey(lane)].name, "title": q.title, "description": q.description,
            "why": mi.why, "minutes": q.estimated_minutes, "minimum_minutes": q.minimum_minutes,
            "completion": q.expected_outcome, "criteria": list(q.completion_criteria), "fallback": mi.fallback}


def view(db: Session, player: m.Player) -> dict | None:
    """The rail for Status, or None once Act I is over."""
    stage = player.activation_stage
    if stage in act.DONE:
        return None
    order = lanes_in_order(db, player)
    if not order:
        return None
    quest = db.get(m.Quest, player.activation_quest_id) if player.activation_quest_id else None
    lanes = _mission_lanes(order)
    if quest is not None and (quest.status in ACTIVE + ("done",) or quest.attribute in lanes):
        lane = quest.attribute
        mission = _mission(lane) if quest.template_key == f"activation.{lane}" and lane in lanes else _quest_mission(quest)
    else:
        lane = lanes[0] if lanes else None
        mission = _mission(lane) if lane else None
    scan = _scan_first(db, player, order[0], quest)
    if mission is None and scan is None:
        return None
    others = [k for k in lanes if k != lane]
    prio = priorities(db, player.id)
    out = {"stage": stage, "journey_version": act.JOURNEY_VERSION, "lane_note": LANE_NOTE,
           "focus_lanes": [k for k in order if prio.get(k) == "focus"], "scan": scan,
           "mission": mission, "alternatives": [_mission(k) for k in others[:2]],
           "quest": quests_svc.view(db, quest) if quest else None,
           "next_mission": _mission(others[0]) if others else None,
           "next_note": (f"After your receipt you choose what comes next, like {_mission(others[0])['title'].lower()} "
                         f"for {ATTRIBUTES[AttributeKey(others[0])].name}." if others else
                         "After your receipt you choose what comes next.")}
    progress = db.get(m.PlayerProgress, player.id)
    if not progress or progress.level == 1:
        out["next_note"] = "Fully clear this real mission to reach Level 2. Finishing faster does not reduce the first-clear reward."
    return out


def finish(db: Session, player: m.Player) -> dict:
    """The result receipt is the final tutorial step; no extra target questionnaire is required."""
    db.refresh(player, with_for_update=True)
    if player.activation_stage in act.DONE:
        return {"stage": player.activation_stage}
    q = db.get(m.Quest, player.activation_quest_id) if player.activation_quest_id else None
    if q is None or q.player_id != player.id or q.status != "done":
        raise ApiError(409, "result_required", "Record the first mission's result before finishing its tutorial.")
    _set_stage(player, "activated")
    record_server(db, player, "activation.target_skipped", "quest_reward", subject=("quest", q.id))
    return {"stage": player.activation_stage}


def _set_stage(player: m.Player, stage: str) -> None:
    player.activation_stage = act.advance(player.activation_stage, stage)


def on_quest_fact(player: m.Player, quest: m.Quest) -> None:
    """Server facts move the stage even if the client's event is lost (called from quest start/complete)."""
    if player.activation_quest_id != quest.id or player.activation_stage in act.DONE:
        return
    if quest.status == "done":
        _set_stage(player, "outcome_recorded")
    elif quest.started_at is not None:
        _set_stage(player, "quest_started")


def record(db: Session, player: m.Player, ev: dict, *, stage_after: str | None = None) -> dict:
    """Append one interaction event and move the stage in the same transaction. Idempotent on event_id."""
    existing = db.get(m.InteractionEvent, ev["event_id"])
    if existing is not None:
        if existing.player_id != player.id:
            raise ApiError(409, "conflict", "That event id is already used.")
        return {"event_id": str(existing.event_id), "stage": player.activation_stage, "duplicate": True}
    if ev["event_name"] not in act.EVENTS:
        raise ApiError(400, "invalid_event", "Unknown event name.")
    if ev["event_name"] in act.SERVER_ONLY:
        raise ApiError(400, "invalid_event", "That event is recorded by the server.")
    err = act.validate_context(ev.get("context") or {}, {a.value for a in AttributeKey})
    if err:
        raise ApiError(400, "invalid_event", err.capitalize() + ".")
    if (ev.get("subject_type") is None) != (ev.get("subject_id") is None):
        raise ApiError(400, "invalid_event", "Send subject_type and subject_id together.")

    facts = act.Facts()
    if ev.get("subject_type") == "quest":
        q = db.get(m.Quest, ev["subject_id"])
        if q is None or q.player_id != player.id:
            raise ApiError(404, "not_found", "Quest not found.")
        facts = act.Facts(is_activation_quest=(q.id == player.activation_quest_id), quest_started=q.started_at is not None,
                          quest_done=q.status == "done")
    before = player.activation_stage
    after = stage_after if stage_after is not None else act.transition(before, ev["event_name"], facts)
    player.activation_stage = after
    db.add(m.InteractionEvent(
        event_id=ev["event_id"], player_id=player.id, session_id=ev["session_id"], sequence=ev["sequence"],
        occurred_at=ev["occurred_at"], event_name=ev["event_name"], event_class=act.event_class(ev["event_name"]),
        screen_id=ev["screen_id"],
        journey_version=act.JOURNEY_VERSION, stage_before=before, stage_after=after, subject_type=ev.get("subject_type"),
        subject_id=ev.get("subject_id"), cta_id=ev.get("cta_id"), result=ev["result"], reason_code=ev.get("reason_code"),
        context=ev.get("context") or {}, schema_version=act.SCHEMA_VERSION))
    try:
        db.flush()
    except IntegrityError as exc:   # a reused (session, sequence) pair: the client must not double-count
        raise ApiError(409, "duplicate_sequence", "That event sequence number was already used in this session.") from exc
    return {"event_id": str(ev["event_id"]), "stage": after, "duplicate": False}


def record_server(db: Session, player: m.Player, name: str, screen: str, *, context: dict | None = None,
                  subject: tuple[str, uuid.UUID] | None = None) -> None:
    """Append a server-observed event (setup, planning). It never moves the Act I stage and is never an attempt."""
    session = uuid.uuid5(SERVER_SESSIONS, str(player.id))
    for _ in range(3):   # two server events for one player at once: the loser takes the next sequence number
        seq = 1 + (db.scalar(select(func.coalesce(func.max(m.InteractionEvent.sequence), 0)).where(
            m.InteractionEvent.player_id == player.id, m.InteractionEvent.session_id == session)) or 0)
        try:
            with db.begin_nested():
                db.add(m.InteractionEvent(
                    event_id=uuid.uuid4(), player_id=player.id, session_id=session, sequence=seq, occurred_at=utcnow(),
                    event_name=name, event_class=act.event_class(name), screen_id=screen,
                    journey_version=act.JOURNEY_VERSION, stage_before=player.activation_stage,
                    stage_after=player.activation_stage, subject_type=subject[0] if subject else None,
                    subject_id=subject[1] if subject else None, result="completed", context=context or {},
                    schema_version=act.SCHEMA_VERSION))
                db.flush()
            return
        except IntegrityError:
            continue
    raise ApiError(409, "conflict", "Please try again.")


def on_route_accepted(db: Session, player: m.Player, quest: m.Quest) -> None:
    """A scan route's first real action becomes the Act I mission, unless the player already started one."""
    if player.activation_stage in act.DONE or act.rank(player.activation_stage) >= act.rank("outcome_recorded"):
        return
    current = db.get(m.Quest, player.activation_quest_id) if player.activation_quest_id else None
    if current is not None and current.status in ACTIVE and current.started_at is not None:
        return
    if current is not None and current.status in ACTIVE and current.id != quest.id:
        quests_svc.action(db, player, str(current.id), "cancel", None, reason="Started a scan route instead")
    player.activation_quest_id = quest.id
    _set_stage(player, "mission_selected")


def _create_mission_quest(db: Session, player: m.Player, lane: str) -> m.Quest:
    q = ACTIVATION_MISSIONS[AttributeKey(lane)].quest
    skill = db.scalars(select(m.Skill).where(m.Skill.player_id == player.id, m.Skill.attribute == lane,
                                             m.Skill.key == q.skill)).first()
    made = quests_svc.create(db, player, {
        "kind": q.kind.value, "title": q.title, "description": q.description, "expected_outcome": q.expected_outcome,
        "completion_criteria": list(q.completion_criteria), "attribute": lane, "skill_id": str(skill.id) if skill else None,
        "difficulty": q.difficulty, "estimated_minutes": q.estimated_minutes, "minimum_minutes": q.minimum_minutes,
        "scheduled_date": local_date(player.timezone), "source": "system"})
    quest = db.get(m.Quest, uuid.UUID(made["id"]))
    quest.template_key = q.key
    return quest


def choose_mission(db: Session, player: m.Player, lane: str, ev: dict) -> dict:
    """Pick (or change) the Act I mission, or, after the receipt, add the next mission and finish Act I."""
    if lane not in lanes_in_order(db, player):
        raise ApiError(400, "invalid_lane", "Choose one of your active lanes.")
    if AttributeKey(lane) not in ACTIVATION_MISSIONS:
        raise ApiError(400, "invalid_lane", "Career starts with the Career Scan, not a setup quest.")
    seen = db.get(m.InteractionEvent, ev["event_id"])
    if seen is not None and seen.player_id == player.id:   # a retried tap: never create a second quest
        quest = db.get(m.Quest, seen.subject_id) if seen.subject_id else None
        return {"quest": quests_svc.view(db, quest) if quest else None, "activation": view(db, player)}
    stage = player.activation_stage
    if stage in act.DONE:
        raise ApiError(409, "activation_over", "Your first mission is already behind you. Add quests from Quests.")
    if act.rank(stage) >= act.rank("outcome_recorded"):
        quest = _create_mission_quest(db, player, lane)
        player.activation_quest_id = quest.id
        record(db, player, ev | {"subject_type": "quest", "subject_id": quest.id}, stage_after="activated")
        return {"quest": quests_svc.view(db, quest), "activation": view(db, player)}

    current = db.get(m.Quest, player.activation_quest_id) if player.activation_quest_id else None
    after = "mission_selected"
    if current is not None and current.attribute == lane and current.status in ("planned", "in_progress", "paused"):
        quest, after = current, act.advance(stage, "mission_selected")
    else:
        if current is not None and current.status in ("planned", "in_progress", "paused"):
            quests_svc.action(db, player, str(current.id), "cancel", None, reason="Chose a different first mission")
        quest = _create_mission_quest(db, player, lane)
        player.activation_quest_id = quest.id
    # a new mission resets the journey to `mission_selected` (change lane); never past a recorded outcome
    record(db, player, ev | {"subject_type": "quest", "subject_id": quest.id}, stage_after=after)
    return {"quest": quests_svc.view(db, quest), "activation": view(db, player)}
