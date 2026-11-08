from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, Header, Query, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.ai.gateway import propose_goal
from app.api.deps import Auth, current_auth, full_player, onboarded_player
from app.api.schemas import (AiGoalIn, CancelIn, CheckinIn, CompleteIn, EvidenceIn, GoalIn, GoalPatch, GoalStatusIn,
                             MilestoneIn, MilestonePatch, OrderIn, PriorityIn, QuestIn, QuestPatch, ReflectionIn,
                             RescheduleIn, SkillIn, SkillPatch, SkipIn)
from app.core.config import Settings, get_settings
from app.core.errors import ApiError
from app.core.timeutil import local_date, utcnow
from app.db.models import Player
from app.db.session import get_db
from app.domain.enums import AttributeKey
from app.services import goals, planning, players, progression, quests, skills, views
from app.services.common import idempotent

router = APIRouter(tags=["game"])
IfMatch = Header(default=None, alias="If-Match")
IdemKey = Header(default=None, alias="Idempotency-Key")


def _attr(key: str) -> str:
    if key not in {a.value for a in AttributeKey}:
        raise ApiError(404, "not_found", "Attribute not found.")
    return key


# ---- status (also the wall-dashboard view) -------------------------------------------

@router.get("/status")
def status(view: str = Query("full", pattern="^(full|display)$"), auth: Auth = Depends(current_auth),
           db: Session = Depends(get_db, scope="function")):
    player = auth.player
    if player.onboarding_completed_at is None:
        raise ApiError(409, "onboarding_required", "Finish setting up your Player first.")
    planning.ensure_rollover(db, player)
    return views.status(db, player, display=(view == "display" or auth.scope != "full"))


# ---- attributes & skills -------------------------------------------------------------

@router.get("/attributes")
def attributes(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return skills.attributes_overview(db, player)


@router.get("/attributes/{key}")
def attribute(key: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return views.attribute_detail(db, player, _attr(key))


@router.patch("/attributes/{key}")
def set_priority(key: str, body: PriorityIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    players.set_priority(db, player, _attr(key), body.priority)
    return next(a for a in skills.attributes_overview(db, player) if a["key"] == key)


@router.get("/skills/{skill_id}")
def skill(skill_id: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return skills.get_skill(db, player, skill_id)


@router.post("/skills", status_code=201)
def create_skill(body: SkillIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return skills.create_skill(db, player, body.attribute, body.name, body.parent_id)


@router.patch("/skills/{skill_id}")
def patch_skill(skill_id: str, body: SkillPatch, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return skills.update_skill(db, player, skill_id, body.model_dump(exclude_unset=True))


@router.post("/skills/{skill_id}/evidence", status_code=201)
def add_evidence(skill_id: str, body: EvidenceIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return skills.add_manual_evidence(db, player, skill_id, body.kind, body.note, body.outcome, body.difficulty)


# ---- goals -----------------------------------------------------------------------------

@router.get("/goals")
def list_goals(attribute: str | None = None, status: str | None = None, player: Player = Depends(onboarded_player),
               db: Session = Depends(get_db, scope="function")):
    return goals.list_goals(db, player, attribute, status)


@router.post("/goals", status_code=201)
def create_goal(body: GoalIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return goals.create_goal(db, player, body.model_dump())


@router.put("/goals/order")
def order_goals(body: OrderIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return goals.reorder(db, player, body.ids)


@router.get("/goals/{goal_id}")
def get_goal(goal_id: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return goals.get_goal(db, player, goal_id)


@router.patch("/goals/{goal_id}")
def patch_goal(goal_id: str, body: GoalPatch, if_match: str | None = IfMatch, player: Player = Depends(onboarded_player),
               db: Session = Depends(get_db, scope="function")):
    return goals.update_goal(db, player, goal_id, body.model_dump(exclude_unset=True), if_match)


@router.post("/goals/{goal_id}/status")
def goal_status(goal_id: str, body: GoalStatusIn, if_match: str | None = IfMatch,
                player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return goals.change_status(db, player, goal_id, body.status, if_match)


@router.post("/goals/{goal_id}/milestones", status_code=201)
def add_milestone(goal_id: str, body: MilestoneIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return goals.add_milestone(db, player, goal_id, body.title)


@router.patch("/milestones/{milestone_id}")
def patch_milestone(milestone_id: str, body: MilestonePatch, player: Player = Depends(onboarded_player),
                    db: Session = Depends(get_db, scope="function")):
    return goals.update_milestone(db, player, milestone_id, body.title, body.done)


@router.delete("/milestones/{milestone_id}")
def delete_milestone(milestone_id: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return goals.delete_milestone(db, player, milestone_id)


# ---- quests ----------------------------------------------------------------------------

@router.get("/quests")
def list_quests(status: str | None = None, date_: date | None = Query(None, alias="date"), attribute: str | None = None,
                kind: str | None = None, goal_id: str | None = None, player: Player = Depends(onboarded_player),
                db: Session = Depends(get_db, scope="function")):
    return quests.list_quests(db, player, status, date_, attribute, kind, goal_id)


@router.post("/quests", status_code=201)
def create_quest(body: QuestIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    q = quests.create(db, player, body.model_dump())
    if body.scheduled_date and body.scheduled_date == local_date(player.timezone):
        # A quest added for today should be considered now, not tomorrow. Started and finished items stay put.
        plan = planning.generate(db, player, utcnow(), replan=True)
        view = planning.plan_view(db, player, plan)
        q["in_plan"] = any(i["quest"]["id"] == q["id"] for i in view["items"])
        q["deferred_reason"] = next((d["reason"] for d in view["deferred"] if d["quest_id"] == q["id"]), None)
    return q


@router.get("/quests/{quest_id}")
def get_quest(quest_id: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    from app.db.models import Quest
    from app.services.common import owned
    return quests.view(db, owned(db, Quest, quest_id, player.id, "Quest"))


@router.patch("/quests/{quest_id}")
def patch_quest(quest_id: str, body: QuestPatch, if_match: str | None = IfMatch, player: Player = Depends(onboarded_player),
                db: Session = Depends(get_db, scope="function")):
    return quests.update(db, player, quest_id, body.model_dump(exclude_unset=True), if_match)


def _act(db, player, quest_id, name, if_match, idem, body: dict, **kw):
    status_code, resp = idempotent(db, player.id, idem, {"q": quest_id, "a": name, **body},
                                   lambda: (200, quests.action(db, player, quest_id, name, if_match, **kw)))
    return JSONResponse(resp, status_code=status_code)


@router.post("/quests/{quest_id}/start")
def start(quest_id: str, if_match: str | None = IfMatch, idem: str | None = IdemKey,
          player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return _act(db, player, quest_id, "start", if_match, idem, {})


@router.post("/quests/{quest_id}/pause")
def pause(quest_id: str, if_match: str | None = IfMatch, idem: str | None = IdemKey,
          player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return _act(db, player, quest_id, "pause", if_match, idem, {})


@router.post("/quests/{quest_id}/skip")
def skip(quest_id: str, body: SkipIn, if_match: str | None = IfMatch, idem: str | None = IdemKey,
         player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return _act(db, player, quest_id, "skip", if_match, idem, body.model_dump(), reason=body.reason)


@router.post("/quests/{quest_id}/reschedule")
def reschedule(quest_id: str, body: RescheduleIn, if_match: str | None = IfMatch, idem: str | None = IdemKey,
               player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return _act(db, player, quest_id, "reschedule", if_match, idem, body.model_dump(mode="json"),
                new_date=body.date, confirm=body.confirm)


@router.post("/quests/{quest_id}/cancel")
def cancel(quest_id: str, body: CancelIn | None = None, if_match: str | None = IfMatch, idem: str | None = IdemKey,
           player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    reason = body.reason if body else None
    return _act(db, player, quest_id, "cancel", if_match, idem, {"reason": reason}, reason=reason)


@router.post("/quests/{quest_id}/complete")
def complete(quest_id: str, body: CompleteIn, if_match: str | None = IfMatch, idem: str | None = IdemKey,
             player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    status_code, resp = idempotent(db, player.id, idem, {"q": quest_id, "a": "complete", **body.model_dump()},
                                   lambda: (200, quests.complete(db, player, quest_id, body.model_dump(), if_match)))
    return JSONResponse(resp, status_code=status_code)


# ---- planning ----------------------------------------------------------------------------

@router.get("/plan/today")
def plan_today(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return planning.today_plan(db, player)


@router.post("/plan/today/generate")
def replan(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return planning.plan_view(db, player, planning.generate(db, player, replan=True))


@router.get("/plan/{day}")
def plan_for(day: date, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    plan = planning.plan_for(db, player, day)
    if plan is None:
        raise ApiError(404, "not_found", "No plan for that day.")
    return plan


@router.post("/checkin")
def checkin(body: CheckinIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return planning.checkin(db, player, body.energy, body.focus_minutes, body.mode, body.note)


# ---- reflection, history, insights, log, sync --------------------------------------------

@router.get("/reflections/{day}")
def get_reflection(day: date, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return views.reflection(db, player, day)


@router.put("/reflections/{day}")
def put_reflection(day: date, body: ReflectionIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    if day > local_date(player.timezone):
        raise ApiError(400, "invalid_date", "You can't reflect on a day that hasn't happened yet.")
    return views.save_reflection(db, player, day, body.wins, body.challenges, body.insight)


@router.get("/progress/history")
def history(start: date | None = Query(None, alias="from"), end: date | None = Query(None, alias="to"),
            player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    end = end or local_date(player.timezone)
    start = start or end - timedelta(days=84)
    if (end - start).days > 400:
        raise ApiError(400, "range_too_large", "Ask for at most 400 days at a time.")
    return views.history_view(db, player, start, end)


@router.get("/xp-ledger")
def xp_ledger(limit: int = Query(50, ge=1, le=200), cursor: int | None = None, player: Player = Depends(onboarded_player),
              db: Session = Depends(get_db, scope="function")):
    return views.ledger(db, player, limit, cursor)


@router.get("/achievements")
def achievements(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return progression.achievements_view(db, player.id)


@router.get("/insights")
def insights(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return views.insights(db, player)


@router.post("/insights/{key}/dismiss", status_code=204)
def dismiss(key: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    views.dismiss_insight(db, player, key)
    return Response(status_code=204)


@router.get("/system-log")
def system_log(attribute: str | None = None, limit: int = Query(50, ge=1, le=200), cursor: int | None = None,
               player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return views.system_log(db, player, attribute, limit, cursor)


@router.get("/sync/changes")
def sync_changes(since: int = Query(0, ge=0), player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return views.changes(db, player, since)


@router.post("/ai/goal-proposal")
def ai_goal(body: AiGoalIn, player: Player = Depends(full_player), db: Session = Depends(get_db, scope="function"),
            settings: Settings = Depends(get_settings)):
    return propose_goal(db, settings, player.id, body.text)
