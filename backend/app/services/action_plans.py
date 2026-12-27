"""Private start plans: no model, notifications, rewards or quest mutation."""
import uuid

from app.core.errors import ApiError, Conflict
from app.core.timeutil import utcnow
from app.db import models as m
from app.domain import behavior_design as policy
from app.domain.catalogue import RETIRED_ACTIVATION_KEYS
from app.services.common import owned


def eligible(q):
    return (q.attribute == "work" and q.status in ("planned", "paused", "in_progress")
            and q.template_key not in RETIRED_ACTIVATION_KEYS)


def view(db, player, quest_id):
    q = owned(db, m.Quest, quest_id, player.id, "Quest")
    row = db.get(m.QuestActionPlan, q.id)
    plan = None if row is None else {
        "revision": str(row.revision), "cue_key": row.cue_key, "cue_text": row.cue_text,
        "first_step": row.first_step, "policy_version": row.policy_version,
        "stale": row.quest_hash != policy.quest_hash(q),
        "rehearsed_at": row.rehearsed_at.isoformat() if row.rehearsed_at else None}
    return {"plan": plan, "eligible": eligible(q), "suggestion": {"first_step": policy.first_step(q), "quest_hash": policy.quest_hash(q),
            "cues": [{"key": k, "text": v} for k, v in policy.CUES.items()]},
            "awards_xp": False, "reminders_enabled": False, "opportunity_observed": "unknown"}


def save(db, player, quest_id, body):
    q = owned(db, m.Quest, quest_id, player.id, "Quest", lock=True)
    if not eligible(q):
        raise ApiError(409, "plan_unavailable", "Start plans are available for active Work & Contribution quests.")
    row = db.get(m.QuestActionPlan, q.id)
    if (row.revision if row else None) != body["revision"]:
        raise Conflict("This plan changed on another device. Reload before saving.", code="version_conflict")
    if body["quest_hash"] != policy.quest_hash(q):
        raise Conflict("The quest instructions changed. Reload and review the new first step.", code="quest_changed")
    cue = body["cue_text"].strip() if body["cue_key"] == "custom" else policy.CUES[body["cue_key"]]
    if not cue or len(cue) > 120 or any(ord(c) < 32 for c in cue):
        raise ApiError(422, "invalid_cue", "Use one short, recognizable situation for your cue.")
    step, fingerprint = policy.first_step(q), policy.quest_hash(q)
    changed = row is None or (row.cue_key, row.cue_text, row.quest_hash) != (body["cue_key"], cue, fingerprint)
    if row is None:
        row = m.QuestActionPlan(quest_id=q.id, player_id=player.id)
        db.add(row)
    row.cue_key, row.cue_text, row.first_step = body["cue_key"], cue, step
    row.quest_hash, row.policy_version, row.revision = fingerprint, policy.VERSION, uuid.uuid4()
    if changed:
        row.rehearsed_at = None
    if body["rehearsed"]:
        row.rehearsed_at = row.rehearsed_at or utcnow()
    db.flush()
    return view(db, player, quest_id)


def remove(db, player, quest_id, revision):
    q = owned(db, m.Quest, quest_id, player.id, "Quest", lock=True)
    row = db.get(m.QuestActionPlan, q.id)
    if row and row.revision != revision:
        raise Conflict("This plan changed on another device. Reload before removing it.", code="version_conflict")
    if row:
        db.delete(row)
        db.flush()
    return view(db, player, quest_id)
