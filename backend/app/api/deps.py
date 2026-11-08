"""Request dependencies: database session, current Player, scope checks, lazy day rollover."""
from __future__ import annotations

import uuid
from dataclasses import dataclass

import jwt
from fastapi import Depends, Header, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import ApiError
from app.core.security import decode_access_token
from app.core.timeutil import utcnow
from app.db.models import AuthSession, Player
from app.db.session import get_db


@dataclass
class Auth:
    player: Player
    session_id: uuid.UUID
    scope: str


def _bearer(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise ApiError(401, "unauthorized", "Sign in to continue.")
    return authorization.split(" ", 1)[1].strip()


def current_auth(request: Request, db: Session = Depends(get_db, scope="function"), settings: Settings = Depends(get_settings),
                 authorization: str | None = Header(default=None)) -> Auth:
    try:
        claims = decode_access_token(_bearer(authorization), settings.jwt_secret)
    except jwt.ExpiredSignatureError:
        raise ApiError(401, "token_expired", "Your session needs refreshing.")
    except jwt.InvalidTokenError:
        raise ApiError(401, "unauthorized", "Sign in to continue.")
    sid = uuid.UUID(claims["sid"])
    s = db.scalars(select(AuthSession).where(AuthSession.id == sid)).first()
    if s is None or s.revoked_at is not None or s.expires_at <= utcnow():
        raise ApiError(401, "unauthorized", "Your session has ended. Sign in again.")
    player = db.get(Player, uuid.UUID(claims["sub"]))
    if player is None:
        raise ApiError(401, "unauthorized", "Sign in to continue.")
    return Auth(player, sid, claims.get("scope", "full"))


def full_player(request: Request, auth: Auth = Depends(current_auth), db: Session = Depends(get_db, scope="function")) -> Player:
    """A Player with a full-scope token. Runs the lazy day rollover before any read or write."""
    if auth.scope != "full":
        raise ApiError(403, "forbidden", "This device can only show the display view.")
    from app.services.planning import ensure_rollover  # local import avoids a cycle
    ensure_rollover(db, auth.player)
    return auth.player


def onboarded_player(player: Player = Depends(full_player)) -> Player:
    if player.onboarding_completed_at is None:
        raise ApiError(409, "onboarding_required", "Finish setting up your Player first.")
    return player
