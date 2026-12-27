"""The closed circle: invites, password codes, the privacy record and feedback."""
import threading
from datetime import timedelta

import pytest
from alembic import command
from sqlalchemy import select, text

from app import founders
from app.api.v1.auth import limiter
from app.api.v1.circle import limiter as note_limiter
from app.core.config import get_settings
from app.core.timeutil import utcnow
from app.db import models as m
from app.services import circle

from .conftest import PASSWORD, setup_player

API = "/api/v1"


@pytest.fixture
def closed(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "invites_enabled", True)
    monkeypatch.setattr(s, "allow_registration", False)
    monkeypatch.setattr(s, "password_reset_mode", "code")
    note_limiter.reset()


def _invite(db_factory, label="Priya") -> str:
    with db_factory() as db:
        code = circle.new_invite(db, label)
        db.commit()
        return code


def _join(client, code, email="priya@example.com", **over):
    limiter.reset()
    return client.post(f"{API}/auth/setup", json={"email": email, "password": PASSWORD, "display_name": "Priya", "invite_code": code,
                                                  "privacy_version": circle.PRIVACY_VERSION} | over)


def test_even_the_first_account_needs_an_invite(client, closed):
    status = client.get(f"{API}/auth/status").json()
    assert status["invite_only"] and status["password_reset"] and not status["registration_open"]
    assert _join(client, None).json()["error"]["code"] == "invite_needed"
    assert _join(client, "ABCD-EFGH-JKMN").status_code == 403


def test_an_invite_works_once_and_forgives_how_it_is_typed(client, closed, db_factory):
    code = _invite(db_factory)
    assert _join(client, code, privacy_version=None).json()["error"]["code"] == "privacy_note"     # and the invite is still good
    r = _join(client, f"  {code.lower().replace('-', ' ')} ")
    assert r.status_code == 201
    assert _join(client, code, "other@example.com").status_code == 403
    with db_factory() as db:
        i = db.scalars(select(m.Invite)).one()
        assert i.used_at and str(i.used_by) == r.json()["player"]["id"] and code.replace("-", "") not in (i.code_hash, i.label)
        assert db.scalars(select(m.PrivacyNotice)).one().version == circle.PRIVACY_VERSION


def test_a_taken_email_does_not_use_up_the_invite(client, closed, db_factory):
    assert _join(client, _invite(db_factory)).status_code == 201
    code = _invite(db_factory, "Ravi")
    assert _join(client, code).status_code == 409
    assert _join(client, code, "ravi@example.com").status_code == 201


def test_old_and_closed_invites_do_not_work(client, closed, db_factory, capsys):
    old, shut = _invite(db_factory, "Old"), _invite(db_factory, "Shut")
    with db_factory() as db:
        db.scalars(select(m.Invite).where(m.Invite.label == "Old")).one().expires_at = utcnow() - timedelta(minutes=1)
        db.scalars(select(m.Invite).where(m.Invite.label == "Shut")).one().revoked_at = utcnow()
        db.commit()
    assert _join(client, old).status_code == 403 and _join(client, shut).status_code == 403


def test_two_people_cannot_share_one_invite_at_the_same_moment(client, closed, db_factory):
    code, got = _invite(db_factory), []
    limiter.reset()
    body = lambda n: {"email": f"p{n}@example.com", "password": PASSWORD, "display_name": "P", "invite_code": code, "privacy_version": circle.PRIVACY_VERSION}
    threads = [threading.Thread(target=lambda n=n: got.append(client.post(f"{API}/auth/setup", json=body(n)).status_code)) for n in range(4)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(got) == [201, 403, 403, 403]


def test_invites_change_nothing_where_they_are_off(client):
    assert not client.get(f"{API}/auth/status").json()["invite_only"]
    setup_player(client)
    assert _join(client, None).json()["error"]["code"] == "registration_closed"
    assert client.post(f"{API}/auth/password-reset", json={"email": "a@example.com", "code": "x", "new_password": PASSWORD}).status_code == 404


def _reset(client, code, email="priya@example.com", new="a brand new passphrase"):
    limiter.reset()
    return client.post(f"{API}/auth/password-reset", json={"email": email, "code": code, "new_password": new})


def test_a_password_code_works_once_for_one_person_and_signs_out_everywhere(client, closed, db_factory):
    a = _join(client, _invite(db_factory)).json()
    _join(client, _invite(db_factory, "Ravi"), "ravi@example.com")
    h = {"Authorization": f"Bearer {a['access_token']}"}
    with db_factory() as db:
        code = circle.reset_code(db, get_settings(), " Priya@Example.com ")
        assert circle.reset_code(db, get_settings(), "nobody@example.com") is None
    wrong = _reset(client, code, "ravi@example.com").json()["error"]
    assert wrong["message"] == _reset(client, code, "nobody@example.com").json()["error"]["message"]     # says nothing about who has an account
    assert _reset(client, "").status_code == 422 and _reset(client, "-").status_code == 400
    assert _reset(client, code, new="short").status_code == 422
    assert _reset(client, code.lower()).status_code == 204
    assert client.get(f"{API}/me", headers=h).status_code == 401
    assert _reset(client, code).status_code == 400
    limiter.reset()
    login = lambda pw: client.post(f"{API}/auth/login", json={"email": "priya@example.com", "password": pw}).status_code
    assert (login(PASSWORD), login("a brand new passphrase")) == (401, 200)


def test_a_password_code_lasts_until_the_end_of_tomorrow(client, closed, db_factory, monkeypatch):
    _join(client, _invite(db_factory))
    with db_factory() as db:
        code = circle.reset_code(db, get_settings(), "priya@example.com")
    now = utcnow()
    monkeypatch.setattr(circle, "utcnow", lambda: now + timedelta(days=2))
    assert _reset(client, code).status_code == 400
    monkeypatch.setattr(circle, "utcnow", lambda: now + timedelta(days=1))
    assert _reset(client, code).status_code == 204


def test_guessing_password_codes_is_slowed_down_per_email(client, closed):
    limiter.reset()
    codes = [client.post(f"{API}/auth/password-reset", json={"email": "a@example.com", "code": "x", "new_password": PASSWORD}, headers={"x-real-ip": f"10.0.0.{i}"}).status_code
             for i in range(get_settings().login_rate_per_minute + 1)]
    assert codes[-1] == 429


def test_notes_reach_the_founders_before_onboarding_too_and_hard_words_open_help(client, closed, db_factory, capsys, monkeypatch):
    r = _join(client, _invite(db_factory)).json()
    h = {"Authorization": f"Bearer {r['access_token']}"}
    send = lambda **o: client.post(f"{API}/feedback", headers=h, json={"kind": "idea", "screen": "onboarding", "note": "Love the hexagon"} | o)
    assert send().json() == {"safety": {"help_card": False}}
    assert send(note="I want to die").json() == {"safety": {"help_card": True}}
    assert send(note="   ").status_code == 422 and send(kind="rant").status_code == 422 and send(screen="/path/1").status_code == 422
    assert client.post(f"{API}/feedback", json={"kind": "idea", "screen": "x", "note": "n"}).status_code == 401
    monkeypatch.setattr(founders, "session_factory", lambda: db_factory)
    assert founders.main(["feedback"]) == 0
    assert "Priya  [idea, onboarding]" in capsys.readouterr().out
    assert len(client.get(f"{API}/me/export", headers=h).json()["feedback"]) == 2


def test_deleting_an_account_leaves_no_name_behind(client, closed, db_factory):
    r = _join(client, _invite(db_factory)).json()
    h = {"Authorization": f"Bearer {r['access_token']}"}
    client.post(f"{API}/feedback", headers=h, json={"kind": "idea", "screen": "status", "note": "hi"})
    assert client.request("DELETE", f"{API}/me", headers=h, json={"password": PASSWORD}).status_code == 204
    with db_factory() as db:
        i = db.scalars(select(m.Invite)).one()
        assert (i.label, i.used_by) == ("", None) and i.used_at is not None
        assert not db.scalars(select(m.Feedback)).all() and not db.scalars(select(m.PrivacyNotice)).all()


def test_the_founders_tool(client, closed, db_factory, capsys, monkeypatch):
    monkeypatch.setattr(founders, "session_factory", lambda: db_factory)
    monkeypatch.setattr(get_settings(), "public_url", "https://ascend.example/")
    assert founders.main(["invite", "Priya"]) == 0
    out = capsys.readouterr().out
    code = out.split("Priya: ")[1].split()[0]
    assert f"https://ascend.example/#invite={code}" in out
    assert _join(client, code).status_code == 201
    founders.main(["invite", "Ravi"])
    founders.main(["revoke", "Ravi"])
    founders.main(["revoke", "Priya"])                                      # someone who joined can't be un-invited this way
    capsys.readouterr()
    founders.main(["invites"])
    lines = capsys.readouterr().out.splitlines()
    assert "joined" in lines[0] and "closed" in lines[1]
    assert founders.main(["reset", "priya@example.com"]) == 0 and founders.main(["reset", "x@example.com"]) == 1
    assert founders.main([]) == 2 and founders.main(["invite", " "]) == 2


def test_rolling_back_sets_the_circle_aside_and_brings_it_back(client, closed, db_factory, engine):
    from .test_six_lanes_migration import _cfg
    r = _join(client, _invite(db_factory)).json()
    client.post(f"{API}/feedback", headers={"Authorization": f"Bearer {r['access_token']}"}, json={"kind": "liked", "screen": "status", "note": "Keep me"})
    engine.dispose()
    try:
        command.downgrade(_cfg(), "0015")
        with engine.connect() as c:
            assert c.execute(text("SELECT to_regclass('feedback')")).scalar() is None
    finally:
        command.upgrade(_cfg(), "head")
    with engine.connect() as c:
        assert c.execute(text("SELECT note FROM feedback")).scalar() == "Keep me"
        assert c.execute(text("SELECT count(*) FROM invites WHERE used_at IS NOT NULL")).scalar() == 1
