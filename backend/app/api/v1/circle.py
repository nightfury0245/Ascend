from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import full_player
from app.api.schemas import FeedbackIn
from app.core.errors import ApiError
from app.core.security import RateLimiter
from app.db.models import Player
from app.db.session import get_db
from app.services import circle as svc

router = APIRouter(tags=["circle"])
limiter = RateLimiter(6)


@router.post("/feedback", status_code=201)
def feedback(body: FeedbackIn, player: Player = Depends(full_player), db: Session = Depends(get_db, scope="function")):
    if not limiter.allow(str(player.id)):
        raise ApiError(429, "rate_limited", "That’s a lot at once. Wait a minute and send the next one.")
    return svc.give_feedback(db, player, kind=body.kind, screen=body.screen, note=body.note)
