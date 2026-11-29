"""OLE operator preview smoke check. No consent changes, provider requests or rewards."""
import json
import uuid

from sqlalchemy import func, select

from app.core.config import get_settings
from app.db import models as m
from app.db.session import session_factory
from app.services import voice


s = get_settings()
assert not s.voice_live_enabled and not s.voice_number_verified and not voice.provider_ready(s)
with session_factory()() as db:
    player = db.get(m.Player, uuid.UUID(s.voice_test_player_id))
    assert player is not None
    before = db.scalar(select(func.count()).select_from(m.XpLedger))
    preview = voice.prepare(db, player, s, "preview")
    settings = voice.settings_view(db, player, s)
    assert preview["status"] == "previewed" and preview["awards_xp"] is False
    assert settings["enabled"] is False and settings["live_ready"] is False
    assert db.scalar(select(func.count()).select_from(m.XpLedger)) == before
    db.commit()
    print(json.dumps({"preview": preview, "settings": settings, "xp_ledger_unchanged": True,
                      "provider_requests": 0, "consent_changed": False}))
