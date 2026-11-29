from datetime import timedelta
from typing import Literal

import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import Auth, current_auth, onboarded_player
from app.core.config import Settings, get_settings
from app.core.errors import ApiError
from app.core.timeutil import utcnow
from app.db import models as m
from app.db.session import get_db
from app.services import internet_calls as service
from app.services.common import owned

router = APIRouter(prefix="/internet-calls", tags=["internet calling"])


class Start(BaseModel):
    model_config = ConfigDict(extra="forbid")
    speech_consent: Literal[True]


class History(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=1200, repr=False)


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    audio: str = Field(min_length=1, max_length=900000, repr=False)
    history: list[History] = Field(default_factory=list, max_length=6, repr=False)


def call(db, player, ident, auth=None):
    row = owned(db, m.InternetCall, ident, player.id, "Call", lock=True)
    service.expire(row)
    if auth and (row.status != "active" or row.device_session != auth.session_id):
        raise ApiError(409, "call_not_active", "The call ended or was answered on another device.")
    return row


@router.get("")
def overview(player=Depends(onboarded_player), db: Session = Depends(get_db, scope="function"),
             config: Settings = Depends(get_settings)):
    rows = list(db.scalars(select(m.InternetCall).where(m.InternetCall.player_id == player.id)
                           .order_by(m.InternetCall.created_at.desc()).limit(5).with_for_update()))
    for row in rows:
        service.expire(row)
    return {"configured": bool(config.audio_worker_url and config.audio_worker_key),
            "calls": [service.view(row) for row in rows]}


@router.get("/health")
def health(player=Depends(onboarded_player), config: Settings = Depends(get_settings)):
    if not config.audio_worker_url or not config.audio_worker_key:
        return {"ready": False}
    try:
        r = httpx.get(config.audio_worker_url.rstrip("/") + "/health", timeout=3)
        return {"ready": r.status_code == 200}
    except httpx.HTTPError:
        return {"ready": False}


@router.post("", status_code=201)
def start(body: Start, player=Depends(onboarded_player), db: Session = Depends(get_db, scope="function"),
          config: Settings = Depends(get_settings)):
    if not config.audio_worker_url or not config.audio_worker_key:
        raise ApiError(503, "speech_unavailable", "The speech service is not connected yet.")
    db.get(m.Player, player.id, with_for_update=True)
    active = list(db.scalars(select(m.InternetCall).where(m.InternetCall.player_id == player.id,
                                                  m.InternetCall.status.in_(["ringing", "active"])).with_for_update()))
    for row in active:
        service.expire(row)
        if row.status in ("ringing", "active"):
            return service.view(row)  # repeat taps do not produce another incoming call
    db.flush()
    row = m.InternetCall(player_id=player.id, status="ringing", turns=0,
                         expires_at=utcnow() + timedelta(seconds=30), events=[])
    db.add(row)
    service.event(row, "ringing", reason="user_requested", policy="internet-v1", speech_consent=True)
    db.flush()
    return service.view(row)


@router.post("/{ident}/answer")
def answer(ident: str, player=Depends(onboarded_player), auth: Auth = Depends(current_auth),
           db: Session = Depends(get_db, scope="function")):
    row = call(db, player, ident)
    if row.status == "active" and row.device_session == auth.session_id:
        return service.view(row)
    if row.status != "ringing":
        raise ApiError(409, "call_not_ringing", "This call is no longer ringing.")
    row.status, row.device_session = "active", auth.session_id
    row.expires_at = utcnow() + timedelta(minutes=10)
    service.event(row, "active", reason="answered")
    return service.view(row)


@router.post("/{ident}/greeting")
def greeting(ident: str, player=Depends(onboarded_player), auth: Auth = Depends(current_auth),
             db: Session = Depends(get_db, scope="function"), config: Settings = Depends(get_settings)):
    call(db, player, ident, auth)
    return {"reply": service.GREETING, **service.worker(config, "/speak", {"text": service.GREETING})}


@router.post("/{ident}/turn")
def turn(ident: str, body: Turn, player=Depends(onboarded_player), auth: Auth = Depends(current_auth),
         db: Session = Depends(get_db, scope="function"), config: Settings = Depends(get_settings)):
    row = call(db, player, ident, auth)
    return service.perform_turn(db, row, config, body)


@router.post("/{ident}/end")
def end(ident: str, player=Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    row = call(db, player, ident)
    if row.status in ("ringing", "active"):
        row.status = "declined" if row.status == "ringing" else "ended"
        service.event(row, row.status, reason="user_ended")
    return service.view(row)
