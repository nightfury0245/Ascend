from datetime import timedelta

from sqlalchemy import update

from app.core.config import get_settings
from app.core.timeutil import utcnow
from app.db import models as m
from app.core.security import create_access_token

from .conftest import PASSWORD, onboard, setup_player

API = "/api/v1"


def test_registration_flag_allows_signup_beside_existing_player(client):
    from app.core.config import Settings
    from app.main import app
    setup_player(client)
    app.dependency_overrides[get_settings] = lambda: Settings(allow_registration=True)
    try:
        assert client.get(f"{API}/auth/status").json()["registration_open"]
        response = client.post(f"{API}/auth/setup", json={"email": "new-signup@example.com", "password": PASSWORD, "display_name": "New"})
        assert response.status_code == 201 and not response.json()["player"]["onboarded"]
        duplicate = client.post(f"{API}/auth/setup", json={"email": "new-signup@example.com", "password": PASSWORD, "display_name": "New"})
        assert duplicate.status_code == 409 and duplicate.json()["error"]["code"] == "email_taken"
    finally:
        app.dependency_overrides.clear()


def test_first_run_setup_only_once(client):
    assert client.get(f"{API}/auth/status").json()["setup_required"] is True
    setup_player(client)
    assert client.get(f"{API}/auth/status").json()["setup_required"] is False
    r = client.post(f"{API}/auth/setup", json={"email": "x@example.com", "password": PASSWORD, "display_name": "X"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "registration_closed"


def test_weak_password_and_bad_timezone_rejected(client):
    assert client.post(f"{API}/auth/setup", json={"email": "a@example.com", "password": "seven77", "display_name": "A"}).status_code == 422
    r = client.post(f"{API}/auth/setup", json={"email": "a@example.com", "password": PASSWORD, "display_name": "A",
                                               "timezone": "Mars/Olympus"})
    assert r.status_code == 400


def test_login_and_protected_routes(client):
    setup_player(client)
    assert client.get(f"{API}/me").status_code == 401
    assert client.post(f"{API}/auth/login", json={"email": "dheeraj@example.com", "password": "wrong password!"}).status_code == 401
    r = client.post(f"{API}/auth/login", json={"email": "DHEERAJ@example.com", "password": PASSWORD})
    assert r.status_code == 200
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    me = client.get(f"{API}/me", headers=h)
    assert me.status_code == 200 and me.json()["onboarded"] is False
    assert client.get(f"{API}/status", headers=h).json()["error"]["code"] == "onboarding_required"
    assert client.get(f"{API}/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_refresh_requires_csrf_and_rotates(client, db_factory):
    setup_player(client)
    assert client.cookies.get("ps_refresh") and client.cookies.get("ps_csrf")
    old_refresh = client.cookies.get("ps_refresh")
    assert client.post(f"{API}/auth/refresh").status_code == 403          # cookie without CSRF header
    r = client.post(f"{API}/auth/refresh", headers={"X-CSRF-Token": client.cookies.get("ps_csrf")})
    assert r.status_code == 200 and r.json()["access_token"]
    assert client.cookies.get("ps_refresh") != old_refresh
    # replaying the rotated (stolen) token after the grace window ends the session
    with db_factory() as db:
        db.execute(update(m.AuthSession).values(rotated_at=utcnow() - timedelta(minutes=5)))
        db.commit()
    r = client.post(f"{API}/auth/refresh", json={"refresh_token": old_refresh})
    assert r.status_code == 401
    r = client.post(f"{API}/auth/refresh", headers={"X-CSRF-Token": client.cookies.get("ps_csrf")})
    assert r.status_code == 401


def test_lost_refresh_response_is_forgiven_within_grace(client):
    """A page reload that aborts the refresh response must not sign the Player out."""
    setup_player(client)
    csrf = lambda: {"X-CSRF-Token": client.cookies.get("ps_csrf")}  # noqa: E731
    old_refresh = client.cookies.get("ps_refresh")
    assert client.post(f"{API}/auth/refresh", headers=csrf()).status_code == 200
    lost = client.cookies.get("ps_refresh")
    c = next(c for c in client.cookies.jar if c.name == "ps_refresh")
    client.cookies.delete("ps_refresh")
    client.cookies.set("ps_refresh", old_refresh, domain=c.domain, path=c.path)   # the browser never stored the new cookie
    again = client.post(f"{API}/auth/refresh", headers=csrf())
    assert again.status_code == 200
    newest = client.cookies.get("ps_refresh")
    assert newest not in (old_refresh, lost)
    assert client.post(f"{API}/auth/refresh", headers=csrf()).status_code == 200


def test_logout_revokes_session(client):
    h = setup_player(client)
    assert client.post(f"{API}/auth/logout", headers=h).status_code == 204
    assert client.get(f"{API}/me", headers=h).status_code == 401


def test_expired_access_token(client):
    setup_player(client)
    me = client.post(f"{API}/auth/login", json={"email": "dheeraj@example.com", "password": PASSWORD}).json()
    token = create_access_token(secret=get_settings().jwt_secret, player_id=me["player"]["id"], session_id="00000000-0000-0000-0000-000000000000",
                                scope="full", minutes=-1)
    r = client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "token_expired"


def test_login_rate_limit(client):
    setup_player(client)
    codes = [client.post(f"{API}/auth/login", json={"email": "dheeraj@example.com", "password": "nope nope nope"}).status_code
             for _ in range(get_settings().login_rate_per_minute + 1)]
    assert codes[-1] == 429


def test_native_and_wall_devices(client):
    h = setup_player(client)
    onboard(client, h)
    r = client.post(f"{API}/auth/login", json={"email": "dheeraj@example.com", "password": PASSWORD,
                                               "device": {"kind": "ios", "name": "iPhone"}})
    assert "refresh_token" in r.json()                              # native clients get it in the body
    wall = client.post(f"{API}/auth/login", json={"email": "dheeraj@example.com", "password": PASSWORD,
                                                  "device": {"kind": "wall", "name": "Bedroom tablet"}}).json()
    wh = {"Authorization": f"Bearer {wall['access_token']}"}
    assert wall["device"]["scope"] == "display"
    s = client.get(f"{API}/status", headers=wh)
    assert s.status_code == 200 and "north_star" not in s.json() and len(s.json()["radar"]) == 6
    assert client.get(f"{API}/quests", headers=wh).status_code == 403
    devices = client.get(f"{API}/devices", headers=h).json()
    assert {d["kind"] for d in devices} >= {"web", "ios", "wall"}
    wall_id = next(d["id"] for d in devices if d["kind"] == "wall")
    assert client.delete(f"{API}/devices/{wall_id}", headers=h).status_code == 204
    assert client.get(f"{API}/status", headers=wh).status_code == 401


def test_change_password(client):
    h = setup_player(client)
    other = client.post(f"{API}/auth/login", json={"email": "dheeraj@example.com", "password": PASSWORD,
                                                   "device": {"kind": "ios", "name": "Old phone"}}).json()
    oh = {"Authorization": f"Bearer {other['access_token']}"}
    assert client.post(f"{API}/me/password", json={"current_password": "wrong one!!", "new_password": "another long one"},
                       headers=h).status_code == 400
    assert client.post(f"{API}/me/password", json={"current_password": PASSWORD, "new_password": "another long one"},
                       headers=h).status_code == 204
    assert client.get(f"{API}/me", headers=h).status_code == 200            # this device stays signed in
    assert client.get(f"{API}/me", headers=oh).status_code == 401           # every other session ends
    assert client.post(f"{API}/auth/refresh", json={"refresh_token": other["refresh_token"]}).status_code == 401
    assert client.post(f"{API}/auth/login", json={"email": "dheeraj@example.com", "password": PASSWORD}).status_code == 401
    assert client.post(f"{API}/auth/login", json={"email": "dheeraj@example.com", "password": "another long one"}).status_code == 200


def test_visitor_cannot_pick_their_own_address_when_headers_are_not_trusted(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "trust_client_ip_headers", False)
    codes = [client.post(f"{API}/auth/login", json={"email": "a@example.com", "password": "wrong-password"}, headers={"cf-connecting-ip": f"10.0.0.{i}"}).status_code
             for i in range(get_settings().login_rate_per_minute + 1)]
    assert codes[-1] == 429
