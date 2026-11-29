from typing import Literal

from fastapi import APIRouter, Depends, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import onboarded_player
from app.core.config import Settings, get_settings
from app.core.errors import ApiError
from app.db import models as m
from app.db.session import get_db
from app.services import voice
from app.services.common import idempotent, owned

router = APIRouter(prefix="/voice", tags=["voice pilot"])


class VoiceSettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool


class VoiceRequestIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["preview", "live"] = "preview"


class PhoneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    number: str = Field(min_length=8, max_length=32, repr=False)


@router.get("/settings")
def settings(player: m.Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function"),
             config: Settings = Depends(get_settings)):
    return voice.settings_view(db, player, config)


@router.patch("/settings")
def update(body: VoiceSettingsIn, player: m.Player = Depends(onboarded_player),
           db: Session = Depends(get_db, scope="function"), config: Settings = Depends(get_settings)):
    voice.set_enabled(db, player, body.enabled)
    return voice.settings_view(db, player, config)


@router.post("/calls")
def request(body: VoiceRequestIn, key: str | None = Header(None, alias="Idempotency-Key"),
            player: m.Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function"),
            config: Settings = Depends(get_settings)):
    if not key:
        raise ApiError(400, "idempotency_required", "Use one Idempotency-Key for this call request and its retries.")
    code, out = idempotent(db, player.id, key, {"action": "voice_call", **body.model_dump()},
                           lambda: (201, voice.prepare(db, player, config, body.mode)))
    return JSONResponse(out, status_code=code)


@router.put("/phone")
def link_phone(body: PhoneIn, player: m.Player = Depends(onboarded_player),
               db: Session = Depends(get_db, scope="function"), config: Settings = Depends(get_settings)):
    voice.set_phone(db, player, config, body.number)
    return voice.settings_view(db, player, config)


@router.delete("/phone")
def unlink_phone(player: m.Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function"),
                 config: Settings = Depends(get_settings)):
    voice.set_phone(db, player, config, None)
    return voice.settings_view(db, player, config)


@router.get("/calls")
def calls(player: m.Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return [voice.view(row) for row in db.scalars(select(m.VoiceCall).where(m.VoiceCall.player_id == player.id)
                                                .order_by(m.VoiceCall.created_at.desc()).limit(30))]


@router.post("/calls/{call_id}/cancel")
def cancel(call_id: str, player: m.Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    row = owned(db, m.VoiceCall, call_id, player.id, "Call", lock=True)
    if row.status == "prepared":
        voice.event(row, "canceled", "user_canceled_before_dispatch")
        db.flush()
    elif row.status not in ("canceled", "previewed"):
        raise ApiError(409, "already_dispatched", "This request was already dispatched. Connected audio is capped at 45 seconds, with a 20-second ring timeout; check provider status.")
    return voice.view(row)
