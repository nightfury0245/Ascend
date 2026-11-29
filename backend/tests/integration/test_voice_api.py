from datetime import datetime, timezone
from uuid import UUID

import httpx
import pytest
from alembic import command
from sqlalchemy import select, delete, text

from app.core.config import Settings, get_settings
from app.db import models as m
from app.main import app
from app.services import voice, voice_worker
from .conftest import onboard, setup_player
from .test_core_lanes_migration import _cfg

API = "/api/v1/voice"


@pytest.fixture
def voice_ready(client, monkeypatch):
    h = setup_player(client)
    onboard(client, h)
    pid = client.get("/api/v1/me", headers=h).json()["id"]
    s = Settings(voice_live_enabled=True, voice_test_player_id=pid, voice_test_number="+15551234567",
        voice_number_verified=True, twilio_account_sid="AC" + "a" * 32, twilio_auth_token="synthetic-token",
        twilio_from_number="+15557654321")
    app.dependency_overrides[get_settings] = lambda: s
    assert client.put(API + "/phone", headers=h, json={"number": s.voice_test_number}).status_code == 200
    monkeypatch.setattr(voice, "utcnow", lambda: datetime(2026, 11, 14, 6, tzinfo=timezone.utc))
    monkeypatch.setattr(voice_worker, "utcnow", lambda: datetime(2026, 11, 14, 6, tzinfo=timezone.utc))
    yield h, s
    app.dependency_overrides.clear()


def post(client, h, mode="preview", key="one-call"):
    return client.post(API + "/calls", headers={**h, "Idempotency-Key": key}, json={"mode": mode})


def test_preview_is_audited_and_replayed_without_dialing_or_rewards(client, voice_ready, db_factory, monkeypatch):
    h, s = voice_ready
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: pytest.fail("Preview must never contact a provider"))
    r = post(client, h)
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "previewed" and r.json()["awards_xp"] is False
    assert s.voice_test_number not in r.text and "••••4567" == r.json()["destination"]
    assert post(client, h).json()["id"] == r.json()["id"]
    with db_factory() as db:
        assert db.query(m.VoiceCall).count() == 1 and db.query(m.XpLedger).count() == 0
        assert s.voice_test_number not in str(db.scalars(select(m.VoiceCall)).one().events)


def test_live_defaults_and_destination_override_are_blocked(client, voice_ready):
    h, s = voice_ready
    assert post(client, h, "live").json()["error"]["code"] == "consent_required"
    client.patch(API + "/settings", headers=h, json={"enabled": True})
    s.voice_live_enabled = False
    assert post(client, h, "live").json()["error"]["code"] == "live_disabled"
    s.voice_live_enabled = True
    assert client.post(API + "/calls", headers={**h, "Idempotency-Key": "bad"}, json={"mode": "live", "to": "+15550000000"}).status_code == 422
    assert client.post(API + "/calls", headers=h, json={"mode": "live"}).status_code == 400


def test_worker_sends_one_bounded_call_and_polls_completion(client, voice_ready, db_factory, monkeypatch):
    h, s = voice_ready
    client.patch(API + "/settings", headers=h, json={"enabled": True})
    response = post(client, h, "live")
    assert response.status_code == 201, response.text
    sent = []
    def send(url, **kwargs):
        sent.append(kwargs["data"])
        return httpx.Response(201, request=httpx.Request("POST", url), json={"sid": "CA" + "b" * 32, "status": "queued"})
    monkeypatch.setattr(httpx, "post", send)
    assert voice_worker.dispatch_one(db_factory, s)
    assert not voice_worker.dispatch_one(db_factory, s)
    assert len(sent) == 1 and sent[0]["To"] == s.voice_test_number
    assert sent[0]["Record"] == "false" and sent[0]["TimeLimit"] == "45"
    monkeypatch.setattr(httpx, "get", lambda url, **kw: httpx.Response(200, request=httpx.Request("GET", url), json={"status": "completed"}))
    voice_worker.poll_calls(db_factory, s)
    assert client.get(API + "/calls", headers=h).json()[0]["status"] == "completed"
    assert post(client, h, "live", "second-call").json()["error"]["code"] == "daily_test_limit"


def test_ambiguous_dispatch_is_not_retried(client, voice_ready, db_factory, monkeypatch):
    h, s = voice_ready
    client.patch(API + "/settings", headers=h, json={"enabled": True})
    assert post(client, h, "live").status_code == 201
    def timeout(*a, **kw):
        raise httpx.ReadTimeout("synthetic timeout")
    monkeypatch.setattr(httpx, "post", timeout)
    voice_worker.dispatch_one(db_factory, s)
    assert not voice_worker.dispatch_one(db_factory, s)
    row = client.get(API + "/calls", headers=h).json()[0]
    assert row["status"] == "unknown"
    assert post(client, h, "live", "new-key").json()["error"]["code"] == "call_already_active"


def test_revoking_consent_cancels_waiting_job(client, voice_ready, db_factory, monkeypatch):
    h, s = voice_ready
    client.patch(API + "/settings", headers=h, json={"enabled": True})
    assert post(client, h, "live").status_code == 201
    client.patch(API + "/settings", headers=h, json={"enabled": False})
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: pytest.fail("Revoked request must not dial"))
    assert not voice_worker.dispatch_one(db_factory, s)
    assert client.get(API + "/calls", headers=h).json()[0]["status"] == "canceled"


def test_link_is_masked_not_consent_or_verification_and_is_account_owned(client, voice_ready, db_factory):
    h, s = voice_ready
    s.voice_number_verified = False
    result = client.put(API + "/phone", headers=h, json={"number": "+1 (555) 123-4567"})
    assert result.status_code == 200
    assert result.json()["phone_linked"] and not result.json()["enabled"] and not result.json()["phone_verified"]
    assert result.json()["destination"] == "••••4567" and s.voice_test_number not in result.text
    assert client.put(API + "/phone", headers=h, json={"number": "5551234567"}).status_code == 400
    with db_factory() as db:
        pref = db.get(m.VoicePreference, UUID(s.voice_test_player_id))
        assert pref.destination_hash == voice.target_hash(s) and pref.destination_last4 == "4567"
        assert db.query(m.VoiceCall).count() == db.query(m.XpLedger).count() == 0
    s.allow_registration = True
    other = setup_player(client, email="other-phone@example.com")
    onboard(client, other)
    assert not client.get(API + "/settings", headers=other).json()["phone_linked"]
    assert client.delete(API + "/phone", headers=other).status_code == 200
    assert client.get(API + "/settings", headers=h).json()["phone_linked"]


def test_changing_phone_revokes_consent_cancels_dispatch_and_cannot_redirect(client, voice_ready, db_factory, monkeypatch):
    h, s = voice_ready
    client.patch(API + "/settings", headers=h, json={"enabled": True})
    assert post(client, h, "live").status_code == 201
    changed = client.put(API + "/phone", headers=h, json={"number": "+15550000000"}).json()
    assert not changed["enabled"] and not changed["phone_verified"] and not changed["phone_matches_pilot"]
    assert client.get(API + "/calls", headers=h).json()[0]["status"] == "canceled"
    assert post(client, h, "live", "redirect").status_code == 409
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: pytest.fail("Changed destination must not dispatch"))
    assert not voice_worker.dispatch_one(db_factory, s)
    removed = client.delete(API + "/phone", headers=h).json()
    assert not removed["phone_linked"] and removed["destination"] is None
    assert client.patch(API + "/settings", headers=h, json={"enabled": True}).status_code == 409


def test_private_email_binding_survives_operator_reset_but_does_not_enroll_other_accounts(client, voice_ready, db_factory):
    h, s = voice_ready
    with db_factory() as db:
        player = db.get(m.Player, UUID(s.voice_test_player_id))
        email = player.email
        s.voice_test_account_hash = voice.account_hash(player.email, s)
        db.execute(delete(m.Player).where(m.Player.id == player.id))
        db.commit()
    s.voice_test_player_id = "old-deleted-player"
    h = setup_player(client, email=email)
    onboard(client, h)
    assert client.get(API + "/settings", headers=h).json()["configured_for_player"]
    s.allow_registration = True
    other = setup_player(client, email="not-the-operator@example.com")
    onboard(client, other)
    assert not client.get(API + "/settings", headers=other).json()["configured_for_player"]


def test_phone_migration_refuses_link_loss_and_revokes_legacy_consent(client, voice_ready, engine):
    h, s = voice_ready
    with pytest.raises(RuntimeError, match="Unlink saved phone"):
        command.downgrade(_cfg(), "0008")
    client.patch(API + "/settings", headers=h, json={"enabled": True})
    assert post(client, h, "live").status_code == 201
    client.delete(API + "/phone", headers=h)
    command.downgrade(_cfg(), "0008")
    with engine.begin() as conn:
        conn.execute(text("UPDATE voice_preferences SET enabled=true"))
        conn.execute(text("UPDATE voice_calls SET status='prepared'"))
    command.upgrade(_cfg(), "head")
    result = client.get(API + "/settings", headers=h).json()
    assert not result["enabled"] and not result["phone_linked"]
    row = client.get(API + "/calls", headers=h).json()[0]
    assert row["status"] == "canceled" and row["events"][-1]["reason"] == "phone_link_required"
