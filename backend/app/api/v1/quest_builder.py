from typing import Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends
from pydantic import BaseModel, ConfigDict, Field, StrictInt
from sqlalchemy.orm import Session

from app.api.deps import onboarded_player
from app.core.config import Settings, get_settings
from app.db import models as m
from app.db.session import get_db
from app.services import quest_builder as svc

router = APIRouter(prefix="/quest-builder", tags=["quest builder"])
Lane = Literal["career", "money", "relationships", "workout", "health"]
Style = Literal["mission", "battle", "match", "flashcards"]


class AnswerItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    q: str = Field(min_length=1, max_length=200)
    a: str = Field(min_length=1, max_length=200)


class BuildIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lane: Lane
    style: Style
    answers: list[AnswerItem] = Field(max_length=5)


class PlayIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_index: StrictInt = Field(ge=0, le=4)
    selected_index: StrictInt = Field(ge=0, le=3)


class FeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    value: Literal["spot_on", "too_easy", "too_hard", "not_for_me"]


DB = Depends(get_db, scope="function")


@router.get("")
def intro(tasks: BackgroundTasks, player: m.Player = Depends(onboarded_player), db: Session = DB, settings: Settings = Depends(get_settings)):
    tasks.add_task(svc.warm, settings)
    return svc.intro(db, player, settings)


@router.post("/next-question")
def next_question(body: BuildIn, player: m.Player = Depends(onboarded_player), db: Session = DB,
                  settings: Settings = Depends(get_settings)):
    return svc.next_question(db, player, settings, body.lane, body.style, [a.model_dump() for a in body.answers])


@router.post("/builds", status_code=202)
def start(body: BuildIn, tasks: BackgroundTasks, player: m.Player = Depends(onboarded_player), db: Session = DB,
          settings: Settings = Depends(get_settings)):
    out, run_id = svc.start(db, player, settings, body.lane, body.style, [a.model_dump() for a in body.answers])
    if run_id:
        tasks.add_task(svc.run, run_id, settings)  # runs after the response, once get_db has committed the row
    return out


@router.get("/builds/{build_id}")
def get(build_id: UUID, player: m.Player = Depends(onboarded_player), db: Session = DB):
    return svc.get(db, player, build_id)


@router.post("/builds/{build_id}/answers")
def answer(build_id: UUID, body: PlayIn, player: m.Player = Depends(onboarded_player), db: Session = DB):
    return svc.answer(db, player, build_id, body.question_index, body.selected_index)


@router.post("/builds/{build_id}/accept")
def accept(build_id: UUID, player: m.Player = Depends(onboarded_player), db: Session = DB):
    return svc.accept(db, player, build_id)


@router.post("/builds/{build_id}/feedback")
def feedback(build_id: UUID, body: FeedbackIn, player: m.Player = Depends(onboarded_player), db: Session = DB):
    return svc.feedback(db, player, build_id, body.value)


@router.post("/builds/{build_id}/dismiss")
def dismiss(build_id: UUID, player: m.Player = Depends(onboarded_player), db: Session = DB):
    return svc.dismiss(db, player, build_id)
