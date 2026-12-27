"""Testing tools. Only mounted when UAT_TOOLS is on."""
from typing import Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import onboarded_player
from app.db.models import Player
from app.db.session import get_db
from app.services import uat

router = APIRouter(prefix="/uat", tags=["testing"])


@router.post("/skip-ahead", status_code=204)
def skip_ahead(days: Literal["1", "7"] = "1", player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    uat.skip_ahead(db, player, int(days))
    return Response(status_code=204)
