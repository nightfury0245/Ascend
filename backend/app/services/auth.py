"""Authentication: first-run setup, login, refresh rotation with reuse detection, logout, devices."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.security import (create_access_token, hash_password, hash_token, new_refresh_token, verify_password)
from app.core.timeutil import utcnow, zone
from app.db.models import AuthSession, Device, Player, PrivacyNotice
from app.services import circle

MIN_PASSWORD = 8


@dataclass
class IssuedTokens:
    access_token: str
    refresh_token: str
    expires_in: int
    player: Player
    session: AuthSession
    device: Device


def setup_required(session: Session) -> bool:
    return session.scalar(select(func.count()).select_from(Player)) == 0


def _issue(db: Session, settings: Settings, player: Player, device: Device, user_agent: str | None) -> IssuedTokens:
    refresh = new_refresh_token()
    s = AuthSession(player_id=player.id, device_id=device.id, refresh_token_hash=hash_token(refresh),
                    expires_at=utcnow() + timedelta(days=settings.refresh_token_days), user_agent=(user_agent or "")[:200])
    db.add(s)
    db.flush()
    access = create_access_token(secret=settings.jwt_secret, player_id=str(player.id), session_id=str(s.id),
                                 scope=device.scope, minutes=settings.access_token_minutes)
    return IssuedTokens(access, refresh, settings.access_token_minutes * 60, player, s, device)


def _device(db: Session, player: Player, kind: str, name: str) -> Device:
    d = Device(player_id=player.id, kind=kind, name=name[:80] or kind, scope="display" if kind == "wall" else "full",
               last_seen_at=utcnow())
    db.add(d)
    db.flush()
    return d


def register(db: Session, settings: Settings, *, email: str, password: str, display_name: str, timezone: str,
             device_kind: str, device_name: str, user_agent: str | None, invite_code: str | None = None,
             privacy_version: str | None = None) -> IssuedTokens:
    invite = None
    if settings.invites_enabled and not settings.allow_registration:
        invite = circle.usable_invite(db, invite_code)
        if privacy_version != circle.PRIVACY_VERSION:
            raise ApiError(400, "privacy_note", "Please read the note about your data first.")
    elif not setup_required(db) and not settings.allow_registration:
        raise ApiError(403, "registration_closed", "This System already has a Player. Sign in instead.")
    if len(password) < MIN_PASSWORD:
        raise ApiError(400, "weak_password", f"Use at least {MIN_PASSWORD} characters.")
    zone(timezone)
    email = email.strip().lower()
    if db.scalar(select(Player.id).where(Player.email == email)):
        raise ApiError(409, "email_taken", "That email is already registered.")
    player = Player(email=email, password_hash=hash_password(password), display_name=display_name.strip()[:80],
                    timezone=timezone)
    db.add(player)
    db.flush()
    if invite is not None:
        invite.used_at, invite.used_by = utcnow(), player.id
    if privacy_version == circle.PRIVACY_VERSION:
        db.add(PrivacyNotice(player_id=player.id, version=privacy_version))
    return _issue(db, settings, player, _device(db, player, device_kind, device_name), user_agent)


def login(db: Session, settings: Settings, *, email: str, password: str, device_kind: str, device_name: str,
          user_agent: str | None) -> IssuedTokens:
    player = db.scalars(select(Player).where(Player.email == email.strip().lower())).first()
    if player is None or not verify_password(password, player.password_hash):
        raise ApiError(401, "invalid_credentials", "Email or password is incorrect.")
    return _issue(db, settings, player, _device(db, player, device_kind, device_name), user_agent)


def refresh(db: Session, settings: Settings, token: str) -> IssuedTokens:
    h = hash_token(token)
    s = db.scalars(select(AuthSession).where(AuthSession.refresh_token_hash == h).with_for_update()).first()
    if s is None:
        reused = db.scalars(select(AuthSession).where(AuthSession.previous_token_hash == h).with_for_update()).first()
        if reused is None or reused.revoked_at is not None:
            raise ApiError(401, "invalid_refresh", "Your session has ended. Sign in again.")
        grace = timedelta(seconds=settings.refresh_reuse_grace_seconds)
        if reused.rotated_at is None or utcnow() - reused.rotated_at > grace:
            reused.revoked_at = utcnow()   # a stolen, already-rotated token was replayed: end the session
            db.commit()
            raise ApiError(401, "invalid_refresh", "Your session has ended. Sign in again.")
        # The previous rotation's response never arrived (page reloaded mid-request, flaky network).
        # Within the short grace window, rotate again instead of treating it as theft.
        s, h = reused, reused.previous_token_hash
    if s.revoked_at is not None or s.expires_at <= utcnow():
        raise ApiError(401, "invalid_refresh", "Your session has ended. Sign in again.")
    device = db.get(Device, s.device_id)
    if device is None or device.revoked_at is not None:
        raise ApiError(401, "invalid_refresh", "This device was signed out.")
    new = new_refresh_token()
    s.previous_token_hash, s.refresh_token_hash, s.rotated_at = h, hash_token(new), utcnow()
    device.last_seen_at = utcnow()
    player = db.get(Player, s.player_id)
    access = create_access_token(secret=settings.jwt_secret, player_id=str(player.id), session_id=str(s.id),
                                 scope=device.scope, minutes=settings.access_token_minutes)
    return IssuedTokens(access, new, settings.access_token_minutes * 60, player, s, device)


def logout(db: Session, session_id: uuid.UUID) -> None:
    db.execute(update(AuthSession).where(AuthSession.id == session_id).values(revoked_at=utcnow()))


def list_devices(db: Session, player_id: uuid.UUID) -> list[Device]:
    return list(db.scalars(select(Device).where(Device.player_id == player_id, Device.revoked_at.is_(None))
                           .order_by(Device.last_seen_at.desc().nullslast())))


def revoke_device(db: Session, player_id: uuid.UUID, device_id: uuid.UUID) -> None:
    d = db.scalars(select(Device).where(Device.id == device_id, Device.player_id == player_id)).first()
    if d is None:
        raise ApiError(404, "not_found", "Device not found.")
    d.revoked_at = utcnow()
    db.execute(update(AuthSession).where(AuthSession.device_id == device_id, AuthSession.revoked_at.is_(None))
               .values(revoked_at=utcnow()))


def change_password(db: Session, player: Player, current: str, new: str, keep_session: uuid.UUID | None = None) -> None:
    if not verify_password(current, player.password_hash):
        raise ApiError(400, "invalid_credentials", "Your current password is incorrect.")
    if len(new) < MIN_PASSWORD:
        raise ApiError(400, "weak_password", f"Use at least {MIN_PASSWORD} characters.")
    player.password_hash = hash_password(new)
    # Anyone holding an old session (a lost phone, a shared computer) is signed out; this device stays in.
    db.execute(update(AuthSession).where(AuthSession.player_id == player.id, AuthSession.revoked_at.is_(None),
                                         AuthSession.id != keep_session).values(revoked_at=utcnow()))
