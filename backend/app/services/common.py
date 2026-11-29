"""Shared helpers for services: ownership lookups, System Log entries, sync events, idempotency."""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timedelta
from typing import Any, Callable, TypeVar

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError, Conflict, NotFound
from app.core.timeutil import utcnow
from app.db.models import Event, IdempotencyKey, PlanningDecision

T = TypeVar("T")


def parse_uuid(value: str | uuid.UUID, what: str = "Resource") -> uuid.UUID:
    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(str(value))
    except ValueError:
        raise NotFound(what)


def owned(session: Session, model: type[T], obj_id: str | uuid.UUID, player_id: uuid.UUID, what: str,
          lock: bool = False) -> T:
    stmt = select(model).where(model.id == parse_uuid(obj_id, what), model.player_id == player_id)  # type: ignore[attr-defined]
    if lock:
        stmt = stmt.with_for_update()
    obj = session.scalars(stmt).first()
    if obj is None:
        raise NotFound(what)
    return obj


def check_version(current: int, if_match: str | None) -> None:
    if if_match is None:
        return
    try:
        expected = int(if_match.strip().strip('"').removeprefix("W/").strip('"'))
    except ValueError:
        raise ApiError(400, "invalid_if_match", "If-Match must be the resource version number.")
    if expected != current:
        raise Conflict("This was changed on another device. Reload and try again.", code="version_conflict",
                       current_version=current)


def log_decision(session: Session, player_id: uuid.UUID, *, code: str, title: str, source: str,
                 attribute: str | None = None, change: str | None = None, reasons: list[str] | None = None,
                 expected: str | None = None, ref_type: str | None = None, ref_id: uuid.UUID | None = None,
                 at: datetime | None = None) -> None:
    session.add(PlanningDecision(player_id=player_id, occurred_at=at or utcnow(), attribute=attribute, code=code,
                                 title=title[:200], change=change, reasons=reasons or [], expected=expected,
                                 source=source, ref_type=ref_type, ref_id=ref_id))


def emit(session: Session, player_id: uuid.UUID, type_: str, entity: str, entity_id: Any = None,
         payload: dict | None = None) -> None:
    session.add(Event(player_id=player_id, type=type_, entity=entity,
                      entity_id=str(entity_id) if entity_id is not None else None, payload=payload or {}))


def _request_hash(body: Any) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()


def idempotent(session: Session, player_id: uuid.UUID, key: str | None, body: Any,
               action: Callable[[], tuple[int, dict]]) -> tuple[int, dict]:
    """Run `action` once per Idempotency-Key; replay the stored response for retries."""
    if not key:
        return action()
    if len(key) > 100:
        raise ApiError(400, "invalid_idempotency_key", "Idempotency-Key must be at most 100 characters.")
    rh = _request_hash(body)
    # Serialize the same retry key before reading it; concurrent retries must replay, not collide at commit.
    lock_id = int.from_bytes(hashlib.sha256(f"{player_id}:{key}".encode()).digest()[:8], "big", signed=True)
    session.execute(select(func.pg_advisory_xact_lock(lock_id)))
    existing = session.get(IdempotencyKey, (player_id, key))
    if existing is not None:
        if existing.request_hash != rh:
            raise Conflict("This Idempotency-Key was already used for a different request.", code="idempotency_mismatch")
        return existing.status_code, existing.response
    status, response = action()
    session.add(IdempotencyKey(player_id=player_id, key=key, request_hash=rh, status_code=status,
                               response=json.loads(json.dumps(response, default=str))))
    return status, response


def prune_idempotency(session: Session, older_than_hours: int = 48) -> None:
    session.execute(delete(IdempotencyKey).where(IdempotencyKey.created_at < utcnow() - timedelta(hours=older_than_hours)))
