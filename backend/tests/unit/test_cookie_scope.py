from http.cookies import SimpleCookie
from types import SimpleNamespace as NS

import pytest
from fastapi import Response
from pydantic import ValidationError
from starlette.requests import Request

from app.api.v1 import auth
from app.core.config import Settings


def tokens():
    return NS(access_token="synthetic-access", refresh_token="synthetic-refresh", expires_in=900,
              player=NS(id="player", email="synthetic@example.com", display_name="Synthetic",
                        timezone="Asia/Kolkata", onboarding_completed_at=None),
              device=NS(id="device", kind="web", scope="full"))


def cookies(response):
    result = SimpleCookie()
    for value in response.headers.getlist("set-cookie"):
        result.load(value)
    return result


def test_path_deployment_has_distinct_scoped_cookies_and_preserves_root_defaults():
    response = Response()
    auth._respond(response, Settings(cookie_secure=True, cookie_name_prefix="ascend_play", cookie_path_prefix="/play"), tokens())
    scoped = cookies(response)
    assert set(scoped) == {"ascend_play_refresh", "ascend_play_csrf"}
    assert scoped["ascend_play_refresh"]["path"] == "/play/api/v1/auth"
    assert scoped["ascend_play_csrf"]["path"] == "/play/"
    assert all(row["secure"] and not row["domain"] for row in scoped.values())
    assert scoped["ascend_play_refresh"]["httponly"]
    legacy = Response()
    auth._respond(legacy, Settings(), tokens())
    assert cookies(legacy)["ps_refresh"]["path"] == "/api/v1/auth"
    assert cookies(legacy)["ps_csrf"]["path"] == "/"


def test_refresh_uses_the_new_cookie_even_with_root_app_cookies_present(monkeypatch):
    settings = Settings(cookie_name_prefix="ascend_play", cookie_path_prefix="/play")
    request = Request({"type": "http", "headers": [(b"cookie", b"ps_refresh=old; ps_csrf=old-csrf; ascend_play_refresh=new; ascend_play_csrf=new-csrf")]})
    seen = []
    monkeypatch.setattr(auth.svc, "refresh", lambda db, config, value: seen.append(value) or tokens())
    auth.refresh(request, Response(), body=None, db=None, settings=settings, x_csrf_token="new-csrf")
    assert seen == ["new"]


def test_logout_expires_only_the_new_names_and_paths(monkeypatch):
    monkeypatch.setattr(auth.svc, "logout", lambda *_: None)
    response = auth.logout(Response(), auth=NS(session_id="synthetic"), db=None,
                           settings=Settings(cookie_name_prefix="ascend_play", cookie_path_prefix="/play"))
    result = cookies(response)
    assert set(result) == {"ascend_play_refresh", "ascend_play_csrf"}
    assert result["ascend_play_refresh"]["path"] == "/play/api/v1/auth"
    assert result["ascend_play_csrf"]["path"] == "/play/"
    assert all(row["max-age"] == "0" for row in result.values())


@pytest.mark.parametrize("field,value", [("cookie_name_prefix", "bad;name"), ("cookie_path_prefix", "//other"), ("cookie_path_prefix", "/play/")])
def test_cookie_scope_rejects_invalid_names_and_prefixes(field, value):
    with pytest.raises(ValidationError):
        Settings(**{field: value})
