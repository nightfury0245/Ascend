import base64
import io
import json
import wave
from datetime import timedelta
from uuid import UUID

import httpx
import pytest

from app.core.config import Settings, get_settings
from app.core.timeutil import utcnow
from app.db import models as m
from app.main import app
from app.services import internet_calls as service
from .conftest import PASSWORD, onboard, setup_player

API = "/api/v1/internet-calls"


@pytest.fixture
def ready(client):
    headers = setup_player(client)
    onboard(client, headers)
    settings = Settings(audio_worker_url="http://speech", audio_worker_key="synthetic-worker-key", allow_registration=True)
    app.dependency_overrides[get_settings] = lambda: settings
    yield headers, settings
    app.dependency_overrides.clear()


def begin(client, headers):
    r = client.post(API, headers=headers, json={"speech_consent": True})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def wav():
    raw = io.BytesIO()
    with wave.open(raw, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(16000); f.writeframes(b"\0\0" * 16000)
    return base64.b64encode(raw.getvalue()).decode()


def test_lifecycle_consent_expiry_and_no_game_effects(client, ready, db_factory):
    h, settings = ready
    assert client.post(API, headers=h, json={"speech_consent": False}).status_code == 422
    ident = begin(client, h)
    assert begin(client, h) == ident
    assert client.post(f"{API}/{ident}/end", headers=h).json()["status"] == "declined"
    assert client.post(f"{API}/{ident}/answer", headers=h).status_code == 409
    ident = begin(client, h)
    with db_factory() as db:
        row = db.get(m.InternetCall, UUID(ident)); row.expires_at = utcnow() - timedelta(seconds=1); db.commit()
    assert client.get(API, headers=h).json()["calls"][0]["status"] == "missed"
    ident = begin(client, h)
    assert client.post(f"{API}/{ident}/answer", headers=h).json()["status"] == "active"
    assert client.post(f"{API}/{ident}/end", headers=h).json()["status"] == "ended"
    with db_factory() as db:
        assert db.query(m.XpLedger).count() == db.query(m.Evidence).count() == db.query(m.VoiceCall).count() == 0


def test_ownership_and_only_answering_signin_can_send_speech(client, ready):
    h, _ = ready
    ident = begin(client, h)
    other = setup_player(client, email="other-voice@example.com"); onboard(client, other)
    assert client.post(f"{API}/{ident}/answer", headers=other).status_code == 404
    assert client.post(f"{API}/{ident}/end", headers=other).status_code == 404
    assert client.get(API, headers=other).json()["calls"] == []
    assert client.post(f"{API}/{ident}/answer", headers=h).status_code == 200
    login = client.post("/api/v1/auth/login", json={"email": "dheeraj@example.com", "password": PASSWORD})
    another = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert client.post(f"{API}/{ident}/answer", headers=another).status_code == 409
    assert client.post(f"{API}/{ident}/turn", headers=another, json={"audio": wav()}).status_code == 409
    assert client.post(f"{API}/{ident}/end", headers=another).status_code == 200


def test_speech_turn_metadata_only_and_bounded_audio(client, ready, db_factory, monkeypatch):
    h, _ = ready
    ident = begin(client, h); client.post(f"{API}/{ident}/answer", headers=h)
    calls = []
    def speech(settings, path, body):
        calls.append(path)
        return {"text": "Help me prepare for a Python interview"} if path == "/transcribe" else {"audio": "UklGRg=="}
    monkeypatch.setattr(service, "worker", speech)
    monkeypatch.setattr(service, "reply", lambda *a: ("Try one small practice question.", "strata"))
    assert client.post(f"{API}/{ident}/turn", headers=h, json={"audio": "invalid"}).status_code == 422
    r = client.post(f"{API}/{ident}/turn", headers=h, json={"audio": wav()})
    assert r.status_code == 200, r.text
    assert r.json()["source"] == "strata" and r.json()["turns"] == 1
    assert calls == ["/transcribe", "/speak"]
    with db_factory() as db:
        row = db.get(m.InternetCall, UUID(ident))
        assert row.busy_until is None and row.events[-1]["source"] == "strata"
        assert "Python" not in str(row.events) and "UklGRg" not in str(row.events)
        assert db.query(m.XpLedger).count() == db.query(m.Evidence).count() == 0
        row.busy_until = utcnow() + timedelta(seconds=30); db.commit()
    assert client.post(f"{API}/{ident}/turn", headers=h, json={"audio": wav()}).status_code == 409
    exported = client.get("/api/v1/me/export", headers=h).json()["internet_calls"]
    assert "Python" not in str(exported) and "UklGRg" not in str(exported)


def test_hangup_during_model_work_discards_reply_and_clears_claim(client, ready, db_factory, monkeypatch):
    h, _ = ready
    ident = begin(client, h); client.post(f"{API}/{ident}/answer", headers=h)
    def speech(settings, path, body):
        if path == "/transcribe":
            assert client.post(f"{API}/{ident}/end", headers=h).status_code == 200
            return {"text": "A harmless synthetic question"}
        return {"audio": "unused"}
    monkeypatch.setattr(service, "worker", speech)
    monkeypatch.setattr(service, "reply", lambda *a: ("Discard this reply.", "strata"))
    assert client.post(f"{API}/{ident}/turn", headers=h, json={"audio": wav()}).status_code == 409
    with db_factory() as db:
        row = db.get(m.InternetCall, UUID(ident))
        assert row.status == "ended" and row.busy_until is None


def test_reasoning_timeout_is_honest_fallback_and_no_raw_thinking(monkeypatch):
    settings = Settings(ai_enabled=True, ai_base_url="http://strata/v1", ai_model="synthetic")
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: (_ for _ in ()).throw(httpx.ReadTimeout("timeout")))
    assert service.reply(settings, "test", [])[1] == "fallback"


def test_model_contract_is_checked_before_speaking(monkeypatch):
    settings = Settings(ai_enabled=True, ai_base_url="http://strata/v1", ai_model="synthetic")
    def answer(content):
        def request(url, **kw):
            assert kw["json"]["response_format"] == {"type": "json_object"}
            assert len(kw["json"]["messages"]) == 2
            assert json.loads(kw["json"]["messages"][1]["content"])["current_speech"] == "test"
            return httpx.Response(200, request=httpx.Request("POST", url), json={"choices": [{"message": {"content": content}}]})
        monkeypatch.setattr(httpx, "post", request)
    answer('[]')
    assert service.reply(settings, "test", [])[1] == "fallback"
    answer('<think>private reasoning</think>{"reply":"One small next step."}')
    assert service.reply(settings, "test", []) == ("One small next step.", "strata")
