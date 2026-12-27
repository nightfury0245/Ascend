"""Six lanes: the upgrade screen, offers, moves and "which lane does this sound like?"."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import onboarded_player
from app.api.schemas import LaneMoveIn, LaneSuggestIn
from app.core.config import Settings, get_settings
from app.db.models import Player
from app.db.session import get_db
from app.services import lanes as svc

router = APIRouter(prefix="/lanes", tags=["lanes"])
DB = Depends(get_db, scope="function")


@router.post("/upgrade/seen", status_code=204)
def upgrade_seen(player: Player = Depends(onboarded_player), db: Session = DB):
    svc.seen(db, player)
    return Response(status_code=204)


@router.post("/suggestions/{suggestion_id}/accept")
def accept(suggestion_id: str, player: Player = Depends(onboarded_player), db: Session = DB):
    return svc.answer(db, player, suggestion_id, True)


@router.post("/suggestions/{suggestion_id}/dismiss")
def dismiss(suggestion_id: str, player: Player = Depends(onboarded_player), db: Session = DB):
    return svc.answer(db, player, suggestion_id, False)


@router.post("/moves", status_code=201)
def move(body: LaneMoveIn, player: Player = Depends(onboarded_player), db: Session = DB):
    return svc.move(db, player, str(body.skill_id), body.to)


@router.delete("/moves/{move_id}")
def undo(move_id: str, player: Player = Depends(onboarded_player), db: Session = DB):
    return svc.undo(db, player, move_id)


@router.post("/suggest")
def suggest(body: LaneSuggestIn, player: Player = Depends(onboarded_player), db: Session = DB, settings: Settings = Depends(get_settings)):
    return svc.suggest(db, player, settings, body.title)
