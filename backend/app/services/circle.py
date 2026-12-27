"""What a small invited circle needs: a personal way in, a way back in after a forgotten password, and a way to be heard."""
from __future__ import annotations

import hashlib
import hmac
import logging
import re
import secrets
from datetime import date, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.security import hash_password, hash_token
from app.core.timeutil import utcnow
from app.db.models import AuthSession, Feedback, Invite, Player
from app.domain.safety import needs_help_card

log = logging.getLogger("circle")
PRIVACY_VERSION = "2026-12"
INVITE_DAYS = 14
ALPHABET = "23456789ABCDEFGHJKMNPQRSTVWXYZ"          # no 0/O, 1/I/L or U, so a code can be read out loud


def _shape(raw: str) -> str:
    return "-".join(raw[i:i + 4] for i in range(0, 12, 4))


def _plain(code: str | None) -> str:
    return re.sub(r"[^A-Z0-9]", "", (code or "").upper())


# -------------------------------------------------------------------------------------------------- invites

def new_invite(db: Session, label: str) -> str:
    raw = "".join(secrets.choice(ALPHABET) for _ in range(12))
    db.add(Invite(code_hash=hash_token(raw), label=label.strip()[:80], expires_at=utcnow() + timedelta(days=INVITE_DAYS)))
    db.flush()
    return _shape(raw)


def usable_invite(db: Session, code: str | None) -> Invite:
    """The row is locked, so two people can't use one code at the same moment."""
    plain = _plain(code)
    invite = db.scalars(select(Invite).where(Invite.code_hash == hash_token(plain)).with_for_update()).first() if plain else None
    if invite is None or invite.used_at or invite.revoked_at or invite.expires_at <= utcnow():
        raise ApiError(403, "invite_needed", "That invite code doesn’t work. Check it, or ask the person who invited you for a new one.")
    return invite


# -------------------------------------------------------------------------------------------------- password reset

def reset_on(settings: Settings) -> bool:
    return settings.password_reset_mode.strip().lower() == "code"


def _code_for(settings: Settings, player: Player, day: date) -> str:
    """Nothing is stored. The current password hash is part of the code, so it stops working once the password changes."""
    mac = hmac.new(settings.jwt_secret.encode(), f"password-reset|{player.id}|{player.password_hash}|{day.isoformat()}".encode(), hashlib.sha256).digest()
    n, out = int.from_bytes(mac, "big"), ""
    for _ in range(12):
        n, i = divmod(n, len(ALPHABET))
        out += ALPHABET[i]
    return out


def reset_code(db: Session, settings: Settings, email: str) -> str | None:
    player = db.scalars(select(Player).where(Player.email == email.strip().lower())).first()
    return _shape(_code_for(settings, player, utcnow().date())) if player else None


def reset_password(db: Session, settings: Settings, *, email: str, code: str, new_password: str) -> None:
    player = db.scalars(select(Player).where(Player.email == email.strip().lower()).with_for_update()).first()
    today, plain = utcnow().date(), _plain(code)
    good = [player is not None and hmac.compare_digest(plain, _code_for(settings, player, d)) for d in (today, today - timedelta(days=1))]
    if not any(good):
        raise ApiError(400, "reset_failed", "That email and code don’t match, or the code has expired.")
    player.password_hash = hash_password(new_password)
    db.execute(update(AuthSession).where(AuthSession.player_id == player.id, AuthSession.revoked_at.is_(None)).values(revoked_at=utcnow()))
    log.info("password reset", extra={"player_id": str(player.id)})


# -------------------------------------------------------------------------------------------------- feedback

def give_feedback(db: Session, player: Player, *, kind: str, screen: str, note: str) -> dict:
    db.add(Feedback(player_id=player.id, kind=kind, screen=screen, note=note))
    return {"safety": {"help_card": needs_help_card(note)}}
