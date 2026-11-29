from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, StrictInt
from sqlalchemy.orm import Session
from app.api.deps import onboarded_player
from app.core.config import Settings, get_settings
from app.db import models as m
from app.db.session import get_db
from app.services import practice
from app.services.common import owned

router = APIRouter(prefix="/practice", tags=["daily practice"])


class StartIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic_key: str | None = Field(None, max_length=24)
    goal_id: UUID | None = None
    quest_id: UUID | None = None
    mode: Literal["bank", "ai"] = "bank"


class AnswerIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_index: StrictInt = Field(ge=0, le=4)
    selected_index: StrictInt = Field(ge=0, le=3)


@router.get("")
def overview(goal_id: UUID | None = None, quest_id: UUID | None = None,
             player: m.Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return practice.overview(db, player, goal_id, quest_id)


@router.post("/sessions")
def start(body: StartIn, player: m.Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function"),
          settings: Settings = Depends(get_settings)):
    return practice.start(db, player, settings, **body.model_dump())


@router.get("/sessions/{session_id}")
def session(session_id: UUID, player: m.Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return practice.view(owned(db, m.PracticeSession, session_id, player.id, "Challenge"))


@router.post("/sessions/{session_id}/answers")
def answer(session_id: UUID, body: AnswerIn, player: m.Player = Depends(onboarded_player),
           db: Session = Depends(get_db, scope="function")):
    return practice.answer(db, player, session_id, body.question_index, body.selected_index)
