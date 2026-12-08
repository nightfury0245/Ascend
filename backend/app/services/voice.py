"""Account-owned consent, previews and durable call outbox. Full numbers/secrets never enter call audit."""
import hashlib
import hmac
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.timeutil import utcnow
from app.db import models as m
from app.domain import voice as policy
from app.services.returning import on_break


def target_hash(settings: Settings) -> str:
    return hmac.new(settings.jwt_secret.encode(), settings.voice_test_number.encode(), hashlib.sha256).hexdigest()


def account_hash(email: str, settings: Settings) -> str:
    return hmac.new(settings.jwt_secret.encode(), ("voice-account-v1:" + email.strip().lower()).encode(), hashlib.sha256).hexdigest()


def is_operator(player: m.Player, settings: Settings) -> bool:
    return str(player.id) == settings.voice_test_player_id or bool(settings.voice_test_account_hash and
        hmac.compare_digest(account_hash(player.email, settings), settings.voice_test_account_hash))


def linked_target(pref: m.VoicePreference | None, settings: Settings) -> bool:
    return bool(pref and pref.destination_hash and policy.valid_number(settings.voice_test_number) and
                hmac.compare_digest(pref.destination_hash, target_hash(settings)))


def provider_ready(s: Settings) -> bool:
    import re
    return bool(re.fullmatch(r"AC[0-9a-fA-F]{32}", s.twilio_account_sid) and s.twilio_auth_token
                and policy.valid_number(s.twilio_from_number))


def reason(db: Session, player: m.Player, s: Settings, *, exclude=None) -> str | None:
    if on_break(db, player):
        return "on_break"
    pref = db.get(m.VoicePreference, player.id)
    now = utcnow()
    local = now.astimezone(ZoneInfo(player.timezone))
    midnight = datetime.combine(local.date(), time(), ZoneInfo(player.timezone)).astimezone(timezone.utc)
    active = db.scalar(select(m.VoiceCall.id).where(m.VoiceCall.player_id == player.id, m.VoiceCall.mode == "live",
        m.VoiceCall.status.in_(policy.ACTIVE), m.VoiceCall.id != exclude if exclude else True).limit(1))
    count = db.scalar(select(func.count()).select_from(m.VoiceCall).where(m.VoiceCall.player_id == player.id,
        m.VoiceCall.mode == "live", m.VoiceCall.submitted_at >= midnight)) or 0
    return policy.live_reason(enabled=s.voice_live_enabled, consent=bool(pref and pref.enabled),
        operator=is_operator(player, s), target_valid=policy.valid_number(s.voice_test_number), linked=linked_target(pref, s),
        verified=s.voice_number_verified, provider_ready=provider_ready(s), active=bool(active), calls_today=count, hour=local.hour)


def view(row: m.VoiceCall) -> dict:
    return {"id": str(row.id), "mode": row.mode, "status": row.status,
            "destination": "••••" + row.destination_last4, "script": row.script, "script_version": row.script_version,
            "created_at": row.created_at.isoformat(), "events": row.events, "awards_xp": False}


def settings_view(db: Session, player: m.Player, s: Settings) -> dict:
    pref = db.get(m.VoicePreference, player.id)
    operator = is_operator(player, s)
    matches = linked_target(pref, s)
    blocked = reason(db, player, s)
    return {"enabled": bool(pref and pref.enabled), "configured_for_player": operator,
            "destination": "••••" + pref.destination_last4 if pref and pref.destination_last4 else None,
            "phone_linked": bool(pref and pref.destination_hash), "phone_matches_pilot": matches and operator,
            "phone_verified": bool(matches and operator and s.voice_number_verified),
            "live_ready": blocked is None, "blocked_reason": blocked,
            "provider_connected": provider_ready(s), "recording": False, "scheduled_calls": False,
            "purpose": "connection_test", "script": policy.SCRIPT}


def set_enabled(db: Session, player: m.Player, enabled: bool) -> None:
    db.refresh(player, with_for_update=True)
    pref = db.get(m.VoicePreference, player.id)
    if enabled and not (pref and pref.destination_hash):
        raise ApiError(409, "phone_link_required", "Link your phone before allowing test calls.")
    if pref is None:
        pref = m.VoicePreference(player_id=player.id)
        db.add(pref)
    pref.enabled = enabled
    if enabled:
        pref.consented_at = utcnow()
    if not enabled:
        for row in db.scalars(select(m.VoiceCall).where(m.VoiceCall.player_id == player.id, m.VoiceCall.status == "prepared").with_for_update()):
            event(row, "canceled", "consent_revoked")
    db.flush()


def set_phone(db: Session, player: m.Player, settings: Settings, number: str | None) -> None:
    import re
    normalized = re.sub(r"[\s()\-]", "", number or "")
    if number is not None and not policy.valid_number(normalized):
        raise ApiError(400, "invalid_phone", "Enter a phone number with + and its country code.")
    destination_hash = hmac.new(settings.jwt_secret.encode(), normalized.encode(), hashlib.sha256).hexdigest() if number is not None else None
    db.refresh(player, with_for_update=True)
    pref = db.get(m.VoicePreference, player.id)
    if pref is None:
        pref = m.VoicePreference(player_id=player.id)
        db.add(pref)
        db.flush()
    if pref.destination_hash != destination_hash:
        set_enabled(db, player, False)  # changing/removing a phone cancels pending dispatch and needs fresh consent
        pref.destination_hash = destination_hash
        pref.destination_last4 = normalized[-4:] if number is not None else None
    db.flush()


def event(row: m.VoiceCall, status: str, code: str) -> None:
    row.status = status
    row.events = [*row.events, {"at": utcnow().isoformat(), "status": status, "reason": code}][-32:]


def prepare(db: Session, player: m.Player, s: Settings, mode: str) -> dict:
    db.refresh(player, with_for_update=True)
    if not is_operator(player, s) or not policy.valid_number(s.voice_test_number):
        raise ApiError(409, "voice_not_configured", "The operator's test destination is not configured on this server yet.")
    if not linked_target(db.get(m.VoicePreference, player.id), s):
        raise ApiError(409, "phone_link_required", "Link the configured test phone before previewing or requesting a call.")
    if mode == "live":
        blocked = reason(db, player, s)
        if blocked:
            raise ApiError(409, blocked, "Test call is blocked: " + blocked.replace("_", " ") + ".")
    row = m.VoiceCall(player_id=player.id, mode=mode, status="previewed" if mode == "preview" else "prepared",
        destination_hash=target_hash(s), destination_last4=s.voice_test_number[-4:], script_version=policy.VERSION,
        script=policy.SCRIPT, events=[])
    db.add(row)
    event(row, row.status, "preview_no_network" if mode == "preview" else "manual_test_requested")
    db.flush()
    return view(row)
