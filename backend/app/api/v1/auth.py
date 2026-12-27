from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import Auth, current_auth
from app.api.schemas import LoginIn, RefreshIn, ResetIn, SetupIn
from app.core.config import Settings, get_settings
from app.core.errors import ApiError
from app.core.security import RateLimiter, new_csrf_token, tokens_match
from app.db.session import get_db
from app.services import auth as svc, circle

router = APIRouter(prefix="/auth", tags=["auth"])
limiter = RateLimiter(get_settings().login_rate_per_minute)


def _cookie(settings: Settings, kind: str) -> str:
    return f"{settings.cookie_name_prefix}_{kind}"


def _client(request: Request) -> str:
    if not get_settings().trust_client_ip_headers:
        return request.client.host if request.client else "?"
    return request.headers.get("cf-connecting-ip") or request.headers.get("x-real-ip") or (request.client.host if request.client else "?")


def _respond(response: Response, settings: Settings, t: svc.IssuedTokens) -> dict:
    body = {"access_token": t.access_token, "token_type": "bearer", "expires_in": t.expires_in,
            "player": {"id": str(t.player.id), "email": t.player.email, "display_name": t.player.display_name,
                       "timezone": t.player.timezone, "onboarded": t.player.onboarding_completed_at is not None},
            "device": {"id": str(t.device.id), "kind": t.device.kind, "scope": t.device.scope}}
    if t.device.kind == "web":
        response.set_cookie(_cookie(settings, "refresh"), t.refresh_token, max_age=settings.refresh_token_days * 86400, httponly=True,
                            secure=settings.cookie_secure, samesite="lax", path=settings.cookie_path_prefix + "/api/v1/auth", domain=settings.cookie_domain)
        response.set_cookie(_cookie(settings, "csrf"), new_csrf_token(), max_age=settings.refresh_token_days * 86400, httponly=False,
                            secure=settings.cookie_secure, samesite="lax", path=settings.cookie_path_prefix + "/", domain=settings.cookie_domain)
    else:
        body["refresh_token"] = t.refresh_token   # native clients keep it in secure storage
    return body


@router.get("/status")
def auth_status(db: Session = Depends(get_db, scope="function"), settings: Settings = Depends(get_settings)):
    return {"setup_required": svc.setup_required(db), "registration_open": settings.allow_registration,
            "invite_only": settings.invites_enabled and not settings.allow_registration,
            "password_reset": circle.reset_on(settings), "privacy_version": circle.PRIVACY_VERSION, "ai": settings.ai_enabled}


@router.post("/setup", status_code=201)
def setup(body: SetupIn, request: Request, response: Response, db: Session = Depends(get_db, scope="function"),
          settings: Settings = Depends(get_settings)):
    if not limiter.allow(f"setup:{_client(request)}"):
        raise ApiError(429, "rate_limited", "Too many attempts. Wait a minute and try again.")
    t = svc.register(db, settings, email=body.email, password=body.password, display_name=body.display_name,
                     timezone=body.timezone, device_kind=body.device.kind, device_name=body.device.name,
                     user_agent=request.headers.get("user-agent"), invite_code=body.invite_code,
                     privacy_version=body.privacy_version)
    return _respond(response, settings, t)


@router.post("/password-reset", status_code=204)
def password_reset(body: ResetIn, request: Request, db: Session = Depends(get_db, scope="function"), settings: Settings = Depends(get_settings)):
    if not circle.reset_on(settings):
        raise ApiError(404, "not_found", "Not found.")
    if not limiter.allow(f"reset:{_client(request)}") or not limiter.allow(f"reset-email:{body.email.lower()}"):
        raise ApiError(429, "rate_limited", "Too many attempts. Wait a minute and try again.")
    circle.reset_password(db, settings, email=body.email, code=body.code, new_password=body.new_password)
    return Response(status_code=204)


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db, scope="function"),
          settings: Settings = Depends(get_settings)):
    if not limiter.allow(f"login:{_client(request)}"):
        raise ApiError(429, "rate_limited", "Too many sign-in attempts. Wait a minute and try again.")
    t = svc.login(db, settings, email=body.email, password=body.password, device_kind=body.device.kind,
                  device_name=body.device.name, user_agent=request.headers.get("user-agent"))
    return _respond(response, settings, t)


@router.post("/refresh")
def refresh(request: Request, response: Response, body: RefreshIn | None = None, db: Session = Depends(get_db, scope="function"),
            settings: Settings = Depends(get_settings), x_csrf_token: str | None = Header(default=None)):
    token = body.refresh_token if body and body.refresh_token else None
    if token is None:
        token = request.cookies.get(_cookie(settings, "refresh"))
        if not token:
            raise ApiError(401, "invalid_refresh", "Sign in to continue.")
        if not tokens_match(x_csrf_token, request.cookies.get(_cookie(settings, "csrf"))):
            raise ApiError(403, "csrf_failed", "Security check failed. Reload the page and sign in again.")
    return _respond(response, settings, svc.refresh(db, settings, token))


@router.post("/logout", status_code=204)
def logout(response: Response, auth: Auth = Depends(current_auth), db: Session = Depends(get_db, scope="function"),
           settings: Settings = Depends(get_settings)):
    svc.logout(db, auth.session_id)
    response.delete_cookie(_cookie(settings, "refresh"), path=settings.cookie_path_prefix + "/api/v1/auth", domain=settings.cookie_domain)
    response.delete_cookie(_cookie(settings, "csrf"), path=settings.cookie_path_prefix + "/", domain=settings.cookie_domain)
    response.status_code = 204
    return response
