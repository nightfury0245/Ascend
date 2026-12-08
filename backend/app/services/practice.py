"""Daily practice: resumable, server-graded, capped rewards separate from real-world quest evidence."""
import json
import secrets
import time
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.gateway import _limits
from app.core.config import Settings
from app.core.errors import ApiError
from app.core.timeutil import local_date, utcnow
from app.db import models as m
from app.domain import practice as bank
from app.domain.errors import DuplicateAward
from app.domain.progression import XPAward
from app.services import progression
from app.services.common import owned, log_decision


def context(db: Session, player: m.Player, goal_id: UUID | None = None, quest_id: UUID | None = None) -> dict:
    quest = owned(db, m.Quest, quest_id, player.id, "Quest") if quest_id else None
    if quest and goal_id and quest.goal_id != goal_id:
        raise ApiError(400, "practice_context", "Choose a quest from the selected goal.")
    gid = goal_id or (quest.goal_id if quest else None)
    goal = owned(db, m.Goal, gid, player.id, "Goal") if gid else None
    if not goal and not quest:
        goal = db.scalar(select(m.Goal).where(m.Goal.player_id == player.id, m.Goal.status == "active")
                         .order_by(m.Goal.created_at.desc()).limit(1))
    lane = quest.attribute if quest else goal.attribute if goal else "career"
    if lane not in ("career", "money", "workout"):
        if goal_id or quest_id:
            raise ApiError(400, "practice_lane", "Quick challenges currently cover Career, Money and Workout concepts.")
        goal = None
        lane = "career"
    text = " ".join([quest.title if quest else "", goal.title if goal else ""])
    if player.planner_uses_profile and lane == "career":
        cv = db.scalar(select(m.CareerSource).where(m.CareerSource.player_id == player.id, m.CareerSource.deleted_at.is_(None)).limit(1))
        if cv: text += " " + " ".join(cv.skills)
    return {"topic": bank.topic_for(text, lane), "goal": goal, "quest": quest,
            "title": (goal.title if goal else quest.title if quest else "Build a useful concept each day")}


def today(db: Session, player: m.Player) -> m.PracticeSession | None:
    return db.scalar(select(m.PracticeSession).where(m.PracticeSession.player_id == player.id,
        m.PracticeSession.local_date == local_date(player.timezone)))


def view(row: m.PracticeSession) -> dict:
    return {"id": str(row.id), "day": row.local_date.isoformat(), "topic_key": row.topic_key,
        "topic": bank.TOPICS[row.topic_key][0], "context_title": row.context_title, "source": row.source,
        "questions": [{k: v for k, v in q.items() if k not in ("correct_index", "explanation")} for q in row.questions],
        "answers": row.answers, "completed": row.completed_at is not None,
        "correct": sum(a["correct"] for a in row.answers), "xp_awarded": row.xp_awarded,
        "policy_version": row.policy_version, "quest_cleared": False, "skill_evidence_awarded": False}


def overview(db: Session, player: m.Player, goal_id=None, quest_id=None) -> dict:
    c = context(db, player, goal_id, quest_id)
    current = today(db, player)
    return {"session": view(current) if current else None, "recommended_topic": c["topic"], "context_title": c["title"],
        "topics": [{"key": k, "label": v[0], "attribute": v[1]} for k, v in bank.TOPICS.items()],
        "templates": ["mcq_v1", "true_false_v1"], "question_count": 5, "daily_max_xp": 10}


def select_with_ai(db: Session, player: m.Player, settings: Settings, topic: str) -> tuple[list[str] | None, str]:
    if not player.planner_uses_profile or not (settings.ai_enabled and settings.ai_base_url and settings.ai_model):
        return None, "bank_ai_off"
    candidates = [{"id": f"{topic}:{i}", "concept": q[0]} for i, q in enumerate(bank.BANK[topic])]
    # Narrow, non-personal context only. Never send CV text, profile notes, health data or answers/history.
    messages = [{"role": "system", "content": "Assemble a short practice challenge from these approved templates. "
        "Return JSON only: {question_ids:[five distinct IDs from candidates]}. Choose a coherent progression "
        "from recognition to application. Do not write new questions or answers, invent IDs, award XP or give advice."},
        {"role": "user", "content": json.dumps({"topic": topic, "candidates": candidates})}]
    started, status, usage = time.perf_counter(), "invalid", {}
    try:
        r = httpx.post(settings.ai_base_url.rstrip("/") + "/chat/completions", timeout=min(10, settings.ai_timeout_seconds),
            headers={"Authorization": f"Bearer {settings.ai_api_key}"} if settings.ai_api_key else {},
            json={"model": settings.ai_model, "messages": messages, "temperature": 0,
                  **_limits(settings, 220), "response_format": {"type": "json_object"}})
        r.raise_for_status()
        result = r.json()
        if not isinstance(result, dict): return None, "bank_ai_invalid"
        raw_usage = result.get("usage")
        usage = {k: v for k, v in raw_usage.items() if type(v) is int and v >= 0} if isinstance(raw_usage, dict) else {}
        value = json.loads(result["choices"][0]["message"]["content"])
        ids = value.get("question_ids") if isinstance(value, dict) else None
        if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids): return None, "bank_ai_invalid"
        bank.build(topic, 0, ids)  # validates exact count, uniqueness and topic ownership
        status = "ok"
        return ids, "strata_selected"
    except (httpx.HTTPError, ValueError, TypeError, KeyError, IndexError):
        status = "unavailable"
        return None, "bank_ai_unavailable"
    finally:
        db.add(m.AiRequest(player_id=player.id, feature="practice_selection", provider=settings.ai_base_url[:80],
            model=settings.ai_model[:80], status=status, latency_ms=int((time.perf_counter()-started)*1000),
            tokens_in=usage.get("prompt_tokens"), tokens_out=usage.get("completion_tokens")))


def start(db: Session, player: m.Player, settings: Settings, *, topic_key=None, goal_id=None, quest_id=None, mode="bank") -> dict:
    db.refresh(player, with_for_update=True)
    c = context(db, player, goal_id, quest_id)  # ownership also checked on retries
    existing = today(db, player)
    if existing: return view(existing)
    topic = topic_key or c["topic"]
    if topic not in bank.TOPICS: raise ApiError(400, "practice_topic", "Choose an available practice topic.")
    target = c["quest"] or c["goal"]
    if target and target.attribute != bank.TOPICS[topic][1]:
        c = {"goal": None, "quest": None, "title": "Learn " + bank.TOPICS[topic][0]}
    ids, source = select_with_ai(db, player, settings, topic) if mode == "ai" else (None, "bank")
    row = m.PracticeSession(player_id=player.id, local_date=local_date(player.timezone), topic_key=topic,
        attribute=bank.TOPICS[topic][1], goal_id=c["goal"].id if c["goal"] else None,
        quest_id=c["quest"].id if c["quest"] else None, context_title=c["title"], source=source,
        policy_version=bank.VERSION, questions=bank.build(topic, secrets.randbits(32), ids), answers=[])
    db.add(row); db.flush()
    return view(row)


def answer(db: Session, player: m.Player, session_id: UUID, index: int, selected: int) -> dict:
    db.refresh(player, with_for_update=True)
    row = owned(db, m.PracticeSession, session_id, player.id, "Challenge", lock=True)
    if index < len(row.answers):
        if row.answers[index]["selected_index"] != selected:
            raise ApiError(409, "answer_locked", "That answer is already recorded. Continue with the next question.")
        return view(row)
    if row.completed_at or index != len(row.answers):
        raise ApiError(409, "question_order", "Answer the current question first.")
    q = row.questions[index]
    if selected >= len(q["options"]): raise ApiError(400, "invalid_option", "Choose one of the displayed options.")
    now = utcnow()
    row.answers = [*row.answers, {"question_index": index, "selected_index": selected,
        "correct": selected == q["correct_index"], "correct_index": q["correct_index"],
        "explanation": q["explanation"], "answered_at": now.isoformat()}]
    if len(row.answers) == 5:
        row.completed_at = now
        score = sum(a["correct"] for a in row.answers)
        day = local_date(player.timezone)
        xp = min(score * 2, progression.practice_xp_left(db, player.id, day))
        try:
            row.xp_awarded = progression.record_award(db, player.id,
                XPAward(xp, f"practice:{day.isoformat()}", (("Correct practice answers", str(xp)),) if xp else ()),
                attribute=row.attribute, reason=f"Daily five practice: {score}/5 correct", at=now, day=day)
        except DuplicateAward: row.xp_awarded = 0
        log_decision(db, player.id, code="practice_completed", source="progression", attribute=row.attribute,
            title=f"Daily five: {score}/5 correct", change=f"+{row.xp_awarded} practice XP; no quest cleared",
            reasons=[bank.VERSION, "Server-graded practice is not proof of real-world mastery"], ref_type="practice", ref_id=row.id)
    db.flush()
    return view(row)
