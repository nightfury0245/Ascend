"""Quest Builder service. Strata builds in the background; the player sees an ETA, then plays or accepts the result.

Strata never writes player state: its JSON is checked (domain.quest_builder) and only this service records answers,
XP and quests. Battle XP shares the Daily five cap (10 practice XP a local day); Match/Flashcards pay nothing.
"""
import json
import logging
import time
from datetime import timedelta
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.gateway import _limits
from app.core.config import Settings
from app.core.errors import ApiError
from app.core.timeutil import local_date, utcnow
from app.db import models as m
from app.db import session as dbs
from app.domain import quest_builder as qb
from app.domain.progression import XPAward
from app.services import planning, progression, quests
from app.services.common import log_decision, owned

log = logging.getLogger(__name__)
_last_ask = float("-inf")  # when this process last asked Strata anything; see warm()


def _ai_on(s: Settings) -> bool:
    return bool(s.ai_enabled and s.ai_base_url and s.ai_model)


def _ask(db: Session, s: Settings, player_id: UUID, feature: str, messages: list[dict], answer_tokens: int,
         budget: int, timeout: float):
    """One Strata call; returns parsed JSON or None. Logs an AiRequest row either way."""
    global _last_ask
    _last_ask = time.monotonic()
    started, status, usage = time.perf_counter(), "error", {}
    try:
        r = httpx.post(s.ai_base_url.rstrip("/") + "/chat/completions", timeout=timeout,
                       headers={"Authorization": f"Bearer {s.ai_api_key}"} if s.ai_api_key else {},
                       json={"model": s.ai_model, "messages": messages, "temperature": 0.7,
                             **_limits(s, answer_tokens, budget), "response_format": {"type": "json_object"}})
        r.raise_for_status()
        data = r.json()
        usage = {k: v for k, v in (data.get("usage") or {}).items() if type(v) is int}
        out = json.loads(data["choices"][0]["message"]["content"])
        status = "ok"
        return out
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
        status = "timeout" if isinstance(exc, httpx.TimeoutException) else "error"
        log.warning("quest builder ai failed", extra={"fields": {"feature": feature, "error": type(exc).__name__}})
        return None
    finally:
        db.add(m.AiRequest(player_id=player_id, feature=feature, provider=(s.ai_base_url or "")[:80], model=(s.ai_model or "")[:80],
                           status=status, latency_ms=int((time.perf_counter() - started) * 1000),
                           tokens_in=usage.get("prompt_tokens"), tokens_out=usage.get("completion_tokens")))


def warm(s: Settings) -> None:
    """Background: after a long idle Strata needs ~40 s for its first reply. Wake it while the player is still tapping."""
    global _last_ask
    if not _ai_on(s) or time.monotonic() - _last_ask < 600:
        return
    _last_ask = time.monotonic()
    try:
        httpx.post(s.ai_base_url.rstrip("/") + "/chat/completions", timeout=90,
                   headers={"Authorization": f"Bearer {s.ai_api_key}"} if s.ai_api_key else {},
                   json={"model": s.ai_model, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 1})
    except httpx.HTTPError:
        pass  # the real request reports any problem


def _budgets(s: Settings) -> tuple[int, int]:
    """(follow-up, build) thinking caps. 0 configured means the provider gets no budget field at all."""
    b = s.ai_reasoning_budget_tokens
    return (min(b, 192), max(b, 1024)) if b else (0, 0)


def _eta(db: Session, settings: Settings, style: str) -> int:
    """Average real build time for this style over the last 5 successful builds (+15%), else an estimate from tokens."""
    ms = db.scalars(select(m.AiRequest.latency_ms).where(m.AiRequest.feature == f"quest_build_{style}", m.AiRequest.status == "ok",
                    m.AiRequest.latency_ms.is_not(None)).order_by(m.AiRequest.id.desc()).limit(5)).all()
    return max(5, int(sum(ms) / len(ms) / 1000 * 1.15) + 2) if ms else qb.eta_seconds(style, _budgets(settings)[1], 45.0)


def _last_feedback(db: Session, player: m.Player, lane: str) -> str | None:
    return db.scalar(select(m.QuestBuild.feedback).where(m.QuestBuild.player_id == player.id, m.QuestBuild.lane == lane,
                     m.QuestBuild.feedback.is_not(None)).order_by(m.QuestBuild.created_at.desc()).limit(1))


def _tap_only(player: m.Player, lane: str, answers: list[dict]) -> list[dict]:
    """Mind: only the answers tapped from Ascend's own list go to Strata, unless the Player turned free text on (MIND-02)."""
    if lane != "mind" or player.mind_ai:
        return answers
    known = {(q, o) for q, opts in qb.FIXED["mind"] for o in opts}
    return [a for a in answers if (a["q"], a["a"]) in known]


def _expire(row: m.QuestBuild) -> None:
    # a build orphaned by a restart or a stuck model must not spin forever
    if row.status == "building" and utcnow() - row.created_at > timedelta(seconds=row.eta_seconds * 3 + 120):
        row.status, row.error, row.finished_at = "failed", "Strata took too long. Try again.", utcnow()


def view(row: m.QuestBuild) -> dict:
    _expire(row)
    c = row.content or {}
    out = {"id": str(row.id), "lane": row.lane, "style": row.style, "style_label": qb.STYLES[row.style][0],
           "status": row.status, "eta_seconds": row.eta_seconds, "created_at": row.created_at.isoformat(),
           "elapsed_seconds": int((utcnow() - row.created_at).total_seconds()), "error": row.error,
           "feedback": row.feedback, "quest_id": str(row.quest_id) if row.quest_id else None,
           "xp_awarded": row.xp_awarded, "completed": row.completed_at is not None, "answers": row.answers}
    if not c:
        return out
    quest = {k: c[k] for k in ("title", "persona", "why") if k in c}
    if row.style == "mission":
        quest |= {k: c[k] for k in ("description", "minutes", "criteria")}
    elif row.style == "battle":
        quest |= {"boss": c["boss"], "questions": [{"prompt": q["prompt"], "options": q["options"], "template": q["template"]}
                                                   for q in c["questions"]]}
        out["plays"] = row.plays  # each play carries its own correct_index/explanation once answered
        out["correct"] = sum(p["correct"] for p in row.plays)
    elif row.style == "match":
        quest["pairs"] = c["pairs"]   # graded on the device: Match pays no XP, so the key may travel
    else:
        quest["cards"] = c["cards"]
    out["quest"] = quest
    return out


def intro(db: Session, player: m.Player, settings: Settings) -> dict:
    recent = db.scalars(select(m.QuestBuild).where(m.QuestBuild.player_id == player.id,
                        m.QuestBuild.status.in_(("building", "ready")), m.QuestBuild.completed_at.is_(None),
                        m.QuestBuild.feedback.is_(None)).order_by(m.QuestBuild.created_at.desc()).limit(5)).all()
    saved = {}
    if player.planner_uses_profile:  # reuse last answers only when the player lets the planner use their profile
        for lane in qb.LANES:
            a = db.scalar(select(m.QuestBuild.answers).where(m.QuestBuild.player_id == player.id, m.QuestBuild.lane == lane)
                          .order_by(m.QuestBuild.created_at.desc()).limit(1))
            if a:
                saved[lane] = a
    return {"lanes": list(qb.LANES), "styles": [{"key": k, "label": v[0], "promise": v[1]} for k, v in qb.STYLES.items()],
            "fixed": {lane: [{"question": q, "options": o} for q, o in qs] for lane, qs in qb.FIXED.items()},
            "max_answers": qb.MAX_ANSWERS, "ai_enabled": _ai_on(settings), "saved_answers": saved,
            "builds": [view(r) for r in recent]}


def next_question(db: Session, player: m.Player, settings: Settings, lane: str, style: str, answers) -> dict:
    if style not in qb.STYLES:
        raise ApiError(400, "invalid_style", "Choose a play style.")
    try:
        answers = qb.clean_answers(lane, answers)
    except ValueError:
        raise ApiError(400, "invalid_answers", "Answer the questions with the options shown, or a short reply.")
    if len(answers) >= qb.MAX_ANSWERS or not _ai_on(settings) or (lane == "mind" and not player.mind_ai):
        return {"done": True}
    out = _ask(db, settings, player.id, "quest_followup", qb.followup_messages(lane, style, _tap_only(player, lane, answers)), 160,
               _budgets(settings)[0], 60)  # room for a cold Strata; the proxy allows 75
    asked = {a["q"].lower() for a in answers}
    q = qb.check_followup(out)
    if not q or (not q["done"] and q["question"].lower() in asked):
        return {"done": True}  # Strata unavailable or unusable: build from what we have
    return q


def start(db: Session, player: m.Player, settings: Settings, lane: str, style: str, answers) -> tuple[dict, UUID | None]:
    """Create the build row; the caller schedules run() after the commit. Returns (view, id to run or None)."""
    if style not in qb.STYLES:
        raise ApiError(400, "invalid_style", "Choose a play style.")
    try:
        answers = qb.clean_answers(lane, answers)
    except ValueError:
        raise ApiError(400, "invalid_answers", "Answer the questions with the options shown, or a short reply.")
    if len(answers) < 2:
        raise ApiError(400, "invalid_answers", "Answer the first two questions so the quest fits you.")
    if not _ai_on(settings):
        if style != "mission":
            raise ApiError(409, "ai_off", "This style needs Strata, which is switched off right now. A mission works without it.")
        seen = set(db.scalars(select(m.QuestBuild.content["title"].astext).where(m.QuestBuild.player_id == player.id, m.QuestBuild.lane == lane,
                                                                                m.QuestBuild.content.is_not(None))))
        row = m.QuestBuild(player_id=player.id, lane=lane, style=style, answers=answers, eta_seconds=1, status="ready", finished_at=utcnow(),
                           content=qb.from_catalogue(lane, seen))
        db.add(row)
        db.flush()
        db.refresh(row)
        return view(row), None
    db.refresh(player, with_for_update=True)  # one build at a time per player
    busy = db.scalar(select(m.QuestBuild).where(m.QuestBuild.player_id == player.id, m.QuestBuild.status == "building"))
    if busy:
        _expire(busy)
        if busy.status == "building":
            return view(busy), None
    eta = _eta(db, settings, style)
    row = m.QuestBuild(player_id=player.id, lane=lane, style=style, answers=answers, eta_seconds=eta, status="building")
    db.add(row)
    db.flush()
    db.refresh(row)
    return view(row), row.id


def run(build_id: UUID, settings: Settings) -> None:
    """Background: ask Strata, check the result, store it. Uses its own session; never raises."""
    db = (dbs._factory or dbs.session_factory())()  # the app's configured factory (tests point it at player_test)
    try:
        row = db.get(m.QuestBuild, build_id)
        if not row or row.status != "building":
            return
        player = db.get(m.Player, row.player_id)
        msgs = qb.build_messages(row.lane, row.style, _tap_only(player, row.lane, row.answers), _last_feedback(db, player, row.lane))
        db.commit()  # don't hold a transaction open while Strata thinks for a minute
        content = None
        for _ in range(2):  # one retry: a rejected or dropped reply is common enough to be worth a second try
            out = _ask(db, settings, row.player_id, f"quest_build_{row.style}", msgs, qb.ANSWER_TOKENS[row.style],
                       _budgets(settings)[1], max(settings.ai_timeout_seconds, 150))
            content = qb.check_content(row.style, out)
            if content:
                break
        db.refresh(row)
        if row.status == "building":
            row.finished_at = utcnow()
            if content:
                row.status, row.content = "ready", content
            else:
                row.status, row.error = "failed", "Strata couldn't build a good quest this time. Try again."
        db.commit()
    except Exception:  # noqa: BLE001 - a background task must record failure, not crash the worker
        log.exception("quest build failed")
        db.rollback()
        row = db.get(m.QuestBuild, build_id)
        if row and row.status == "building":
            row.status, row.error, row.finished_at = "failed", "Something went wrong building it. Try again.", utcnow()
            db.commit()
    finally:
        db.close()


def get(db: Session, player: m.Player, build_id: UUID) -> dict:
    return view(owned(db, m.QuestBuild, build_id, player.id, "Quest build"))


def answer(db: Session, player: m.Player, build_id: UUID, index: int, selected: int) -> dict:
    db.refresh(player, with_for_update=True)
    row = owned(db, m.QuestBuild, build_id, player.id, "Quest build", lock=True)
    if row.style != "battle" or row.status not in ("ready", "accepted") or not row.content:
        raise ApiError(409, "not_playable", "This quest isn't a battle that's ready to play.")
    qs = row.content["questions"]
    if index < len(row.plays):
        if row.plays[index]["selected_index"] != selected:
            raise ApiError(409, "answer_locked", "That answer is already recorded. Continue with the next question.")
        return view(row)
    if row.completed_at or index != len(row.plays):
        raise ApiError(409, "question_order", "Answer the current question first.")
    q = qs[index]
    if not 0 <= selected < len(q["options"]):
        raise ApiError(400, "invalid_option", "Choose one of the displayed options.")
    now = utcnow()
    row.plays = [*row.plays, {"question_index": index, "selected_index": selected, "correct": selected == q["correct_index"],
                              "correct_index": q["correct_index"], "explanation": q["explanation"], "answered_at": now.isoformat()}]
    if len(row.plays) == len(qs):
        row.completed_at = now
        score = sum(p["correct"] for p in row.plays)
        day = local_date(player.timezone)
        amount = min(score * 2, progression.practice_xp_left(db, player.id, day))
        row.xp_awarded = progression.record_award(db, player.id, XPAward(amount, f"battle:{row.id}",
            (("Boss battle answers", str(amount)),) if amount else ()), attribute=row.lane,
            reason=f"Boss battle: {score}/{len(qs)} correct", at=now, day=day)
        log_decision(db, player.id, code="battle_completed", source="progression", attribute=row.lane,
                     title=f"Boss battle: {score}/{len(qs)} correct", change=f"+{row.xp_awarded} practice XP; no quest cleared",
                     reasons=[qb.VERSION, "Practice shares the 10 XP daily cap and is not proof of real-world mastery"],
                     ref_type="quest_build", ref_id=row.id)
    db.flush()
    return view(row)


def accept(db: Session, player: m.Player, build_id: UUID) -> dict:
    row = owned(db, m.QuestBuild, build_id, player.id, "Quest build", lock=True)
    if row.style != "mission" or not row.content:
        raise ApiError(409, "not_a_mission", "Only a real-world mission becomes a quest.")
    if row.status == "accepted" and row.quest_id:
        return {"build": view(row), "quest": quests.view(db, db.get(m.Quest, row.quest_id))}
    if row.status != "ready":
        raise ApiError(409, "not_ready", "This mission isn't ready yet.")
    c = row.content
    q = quests.create(db, player, {"title": c["title"], "attribute": row.lane, "kind": "side", "estimated_minutes": c["minutes"],
                                   "minimum_minutes": max(3, c["minutes"] // 2), "description": c["description"],
                                   "completion_criteria": c["criteria"], "expected_outcome": c["criteria"][0],
                                   "scheduled_date": local_date(player.timezone), "source": "ai"})
    row.status, row.quest_id = "accepted", UUID(q["id"])
    db.flush()
    planning.add_to_today(db, player, row.quest_id, planning.ACCEPTED)
    return {"build": view(row), "quest": q}


def feedback(db: Session, player: m.Player, build_id: UUID, value: str) -> dict:
    if value not in qb.FEEDBACK:
        raise ApiError(400, "invalid_feedback", "Pick one of the options.")
    row = owned(db, m.QuestBuild, build_id, player.id, "Quest build", lock=True)
    row.feedback = value
    db.flush()
    return view(row)


def dismiss(db: Session, player: m.Player, build_id: UUID) -> dict:
    row = owned(db, m.QuestBuild, build_id, player.id, "Quest build", lock=True)
    if row.status in ("ready", "failed", "building"):
        row.status = "dismissed"
    db.flush()
    return view(row)
