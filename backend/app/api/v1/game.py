from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID
import json

from fastapi import APIRouter, Depends, Header, Query, Response
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.ai.gateway import propose_goal
from app.api.deps import Auth, current_auth, full_player, onboarded_player
from app.api.schemas import (ActionPlanIn, AiGoalIn, BreakIn, CancelIn, CheckinIn, CompleteIn, EvidenceIn, GoalIn, GoalPatch, GoalStatusIn, PathIn, SpotlightIn, WhenIn,
                             InteractionIn, MilestoneIn, MissionIn, MilestonePatch, OrderIn, PriorityIn, QuestIn, QuestPatch, ReflectionIn,
                             RescheduleIn, ScanAcceptIn, ScanCvIn, ScanDraftIn, SkillIn, SkillPatch, SkipIn, SupportIn, TomorrowIn)
from app.core.config import Settings, get_settings
from app.core.errors import ApiError
from app.core.timeutil import local_date, utcnow
from app.db.models import Player
from app.db.session import get_db
from app.domain.enums import AttributeKey
from app.services import action_plans, activation, character, goal_paths, goals, return_paths, interaction_summary, planning, scans, players, progression, quests, returning, skills, support, views
from app.services.common import idempotent

router = APIRouter(tags=["game"])
IfMatch = Header(default=None, alias="If-Match")
IdemKey = Header(default=None, alias="Idempotency-Key")


def _attr(key: str) -> str:
    if key not in {a.value for a in AttributeKey}:
        raise ApiError(404, "not_found", "Lane not found.")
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


@router.get("/goals/{goal_id}/recap")
def goal_recap(goal_id: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return views.goal_recap(db, player, goal_id)


@router.get("/goals/{goal_id}/path")
def goal_path(goal_id: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return goal_paths.view(db, player, goal_id)


@router.put("/goals/{goal_id}/path")
def put_goal_path(goal_id: str, body: PathIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return goal_paths.put(db, player, goal_id, body.on_path, body.pace, body.has_finish)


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
    return goals.add_milestone(db, player, goal_id, body.title, body.estimated_minutes)


@router.patch("/milestones/{milestone_id}")
def patch_milestone(milestone_id: str, body: MilestonePatch, player: Player = Depends(onboarded_player),
                    db: Session = Depends(get_db, scope="function")):
    return goals.update_milestone(db, player, milestone_id, body.title, body.done, body.estimated_minutes)


@router.delete("/milestones/{milestone_id}")
def delete_milestone(milestone_id: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return goals.delete_milestone(db, player, milestone_id)


# ---- quests ----------------------------------------------------------------------------

@router.get("/quests")
def list_quests(status: str | None = None, date_: date | None = Query(None, alias="date"), attribute: str | None = None,
                kind: str | None = None, goal_id: str | None = None, in_library: bool | None = None, upcoming: bool = False,
                player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return quests.list_quests(db, player, status, date_, attribute, kind, goal_id, in_library=in_library, upcoming=upcoming)


@router.post("/quests", status_code=201)
def create_quest(body: QuestIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    q = quests.create(db, player, body.model_dump())
    if body.scheduled_date and body.scheduled_date == local_date(player.timezone):
        q |= planning.add_to_today(db, player, UUID(q["id"])) | {"in_plan": True}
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


@router.post("/quests/{quest_id}/when")
def quest_when(quest_id: str, body: WhenIn, idem: str | None = IdemKey, player: Player = Depends(onboarded_player),
               db: Session = Depends(get_db, scope="function")):
    code, result = idempotent(db, player.id, idem, {"q": quest_id, "a": "when", **body.model_dump(mode="json")},
                              lambda: (200, quests.when(db, player, quest_id, body.when, body.day)))
    return JSONResponse(result, status_code=code)


@router.post("/quests/{quest_id}/not-today")
def not_today(quest_id: str, idem: str | None = IdemKey, player: Player = Depends(onboarded_player),
              db: Session = Depends(get_db, scope="function")):
    from app.db.models import Quest
    from app.services.common import owned
    code, result = idempotent(db, player.id, idem, {"q": quest_id, "a": "not_today"},
                              lambda: (200, return_paths.not_today(db, player, owned(db, Quest, quest_id, player.id, "Quest", lock=True))))
    return JSONResponse(result, status_code=code)


@router.post("/spotlight", status_code=204)
def spotlight(body: SpotlightIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return_paths.answer(db, player, body.choice)
    return Response(status_code=204)


@router.post("/moments/{moment_id}/hide", status_code=204)
def hide_moment(moment_id: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    character.hide(db, player, moment_id)
    return Response(status_code=204)


@router.post("/quests/{quest_id}/cancel")
def cancel(quest_id: str, body: CancelIn | None = None, if_match: str | None = IfMatch, idem: str | None = IdemKey,
           player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    reason = body.reason if body else None
    return _act(db, player, quest_id, "cancel", if_match, idem, {"reason": reason}, reason=reason)


@router.post("/quests/{quest_id}/support")
def quest_support(quest_id: str, body: SupportIn, idem: str | None = IdemKey,
                  player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    code, result = idempotent(db, player.id, idem, {"q": quest_id, "action": "support", **body.model_dump()},
                              lambda: (200, support.request(db, player, quest_id, body.model_dump())))
    return JSONResponse(result, status_code=code)


@router.get("/quests/{quest_id}/action-plan")
def action_plan(quest_id: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return action_plans.view(db, player, quest_id)


@router.put("/quests/{quest_id}/action-plan")
def save_action_plan(quest_id: str, body: ActionPlanIn, idem: str | None = IdemKey,
                     player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    code, result = idempotent(db, player.id, idem, {"q": quest_id, "action": "save_action_plan", **body.model_dump(mode="json")},
                             lambda: (200, action_plans.save(db, player, quest_id, body.model_dump())))
    return JSONResponse(result, status_code=code)


@router.delete("/quests/{quest_id}/action-plan")
def remove_action_plan(quest_id: str, revision: UUID = Query(), player: Player = Depends(onboarded_player),
                       db: Session = Depends(get_db, scope="function")):
    return action_plans.remove(db, player, quest_id, revision)


@router.get("/quests/{quest_id}/support")
def quest_support_history(quest_id: str, player: Player = Depends(onboarded_player),
                          db: Session = Depends(get_db, scope="function")):
    return support.history(db, player, quest_id)


@router.post("/quests/{quest_id}/complete")
def complete(quest_id: str, body: CompleteIn, if_match: str | None = IfMatch, idem: str | None = IdemKey,
             player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    status_code, resp = idempotent(db, player.id, idem, {"q": quest_id, "a": "complete", **body.model_dump()},
                                   lambda: (200, quests.complete(db, player, quest_id, body.model_dump(), if_match)))
    return JSONResponse(resp, status_code=status_code)


# ---- Act I first session -------------------------------------------------------------------

@router.get("/interactions/summary")
def interaction_rollup(days: int = Query(7, ge=1, le=90), player: Player = Depends(onboarded_player),
                        db: Session = Depends(get_db, scope="function")):
    return interaction_summary.summary(db, player, days)


@router.post("/interactions")
def interaction(body: InteractionIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return activation.record(db, player, body.model_dump())


@router.post("/activation/finish")
def finish_activation(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return activation.finish(db, player)


@router.post("/activation/mission")
def activation_mission(body: MissionIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    out = activation.choose_mission(db, player, body.lane, body.event.model_dump())
    planning.generate(db, player, utcnow(), replan=True)   # the mission belongs in today's plan now, not tomorrow
    return out


# ---- Career and Workout scans -------------------------------------------------------------

@router.get("/scans/catalogue")
def scan_catalogue(player: Player = Depends(onboarded_player)):
    from app.domain.scans import catalogue
    return catalogue()


@router.get("/scans/{lane}")
def scan_get(lane: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return scans.view(db, player, lane)


@router.put("/scans/{lane}")
def scan_save(lane: str, body: ScanDraftIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return scans.save(db, player, lane, body.data, body.revision)


@router.post("/scans/{lane}/route")
def scan_route(lane: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function"),
               settings: Settings = Depends(get_settings)):
    return scans.propose(db, player, settings, lane)


@router.post("/scans/work/cv")
@router.post("/scans/career/cv", include_in_schema=False)
def scan_cv_add(body: ScanCvIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return scans.add_cv(db, player, body.filename, body.content_base64)


@router.delete("/scans/work/cv")
@router.delete("/scans/career/cv", include_in_schema=False)
def scan_cv_remove(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return scans.remove_cv(db, player)


@router.post("/scans/{lane}/route/stream")
def scan_route_stream(lane: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function"),
                       settings: Settings = Depends(get_settings)):
    # The request session closes before streaming. Own the entire proposal transaction in the iterator.
    bind, player_id = db.get_bind(), player.id

    def events():
        yield "data: " + json.dumps({"type": "status", "message": "Finding a first action that fits your time…"}) + "\n\n"
        with Session(bind=bind, expire_on_commit=False) as stream_db:
            try:
                current = stream_db.get(Player, player_id)
                if current is None:
                    raise ApiError(404, "not_found", "Player not found.")
                route = scans.propose(stream_db, current, settings, lane)
                stream_db.commit()  # never expose an actionable route that has not committed
                yield "data: " + json.dumps({"type": "route", "route": route}) + "\n\n"
            except ApiError as exc:
                stream_db.rollback()
                yield "data: " + json.dumps({"type": "error", "code": exc.code, "message": exc.message}) + "\n\n"
            except Exception:
                stream_db.rollback()
                yield "data: " + json.dumps({"type": "error", "code": "route_failed", "message": "Your scan is saved. Try building the route again."}) + "\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.post("/scans/{lane}/accept")
def scan_accept(lane: str, body: ScanAcceptIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return scans.accept(db, player, lane, body.model_dump())


@router.post("/scans/{lane}/skip")
def scan_skip(lane: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return scans.skip(db, player, lane)


# ---- planning ----------------------------------------------------------------------------

@router.get("/plan/today")
def plan_today(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return planning.today_plan(db, player)


@router.post("/plan/today/generate")
def replan(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return planning.plan_view(db, player, planning.generate(db, player, replan=True))


@router.get("/plan/tomorrow")
def plan_tomorrow(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return planning.tomorrow(db, player)


@router.put("/plan/tomorrow")
def keep_tomorrow(body: TomorrowIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return planning.keep_for_tomorrow(db, player, body.ref)


@router.put("/break", status_code=204)
def start_break(body: BreakIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    returning.start_break(db, player, body.days)
    planning.generate(db, player, replan=True)


@router.delete("/break", status_code=204)
def end_break(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    if returning.on_break(db, player):
        returning.end_break(db, player)
        planning.generate(db, player, replan=True)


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


@router.get("/reviews/week/{day}")
def week_review(day: date, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return views.week_review(db, player, day)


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
    return propose_goal(db, settings, player.id, body.text, body.attribute_hint)
