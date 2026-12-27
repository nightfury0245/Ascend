"""Coming back to Ascend: the showing-up streak, breaks and the welcome-back card."""
from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.timeutil import local_date, started_on
from app.db import models as m
from app.domain.streak import MIN_MINUTES, streak as compute
from app.services.common import emit, log_decision

AWAY_DAYS = 14


def current_break(db: Session, player_id, day: date) -> m.Break | None:
    return db.scalars(select(m.Break).where(m.Break.player_id == player_id, m.Break.starts_on <= day,
                                            (m.Break.ends_on.is_(None)) | (m.Break.ends_on >= day)).limit(1)).first()


def on_break(db: Session, player: m.Player, day: date | None = None) -> bool:
    """The one check that pauses plans, prompts and calls."""
    return current_break(db, player.id, day or local_date(player.timezone)) is not None


def break_days(db: Session, player_id, until: date) -> set[date]:
    out: set[date] = set()
    for b in db.scalars(select(m.Break).where(m.Break.player_id == player_id, m.Break.starts_on <= until)):
        end = min(b.ends_on or until, until)
        out |= {b.starts_on + timedelta(days=n) for n in range((end - b.starts_on).days + 1)}
    return out


def counted_days(db: Session, player_id) -> set[date]:
    F, P = m.QuestFeedback, m.PracticeSession
    return (set(db.scalars(select(F.local_date).where(F.player_id == player_id, F.outcome == "cleared", F.actual_minutes >= MIN_MINUTES)))
            | set(db.scalars(select(P.local_date).where(P.player_id == player_id, P.completed_at.is_not(None)))))


def streak(db: Session, player_id, today: date) -> dict:
    rest = set(db.scalars(select(m.DaySummary.local_date).where(m.DaySummary.player_id == player_id, m.DaySummary.rest.is_(True))))
    return compute(today, counted_days(db, player_id), rest | break_days(db, player_id, today))


def start_break(db: Session, player: m.Player, days: int | None) -> None:
    db.refresh(player, with_for_update=True)
    today = local_date(player.timezone)
    row = current_break(db, player.id, today) or m.Break(player_id=player.id, starts_on=today)
    row.ends_on = today + timedelta(days=days - 1) if days else None
    db.add(row)
    db.flush()
    log_decision(db, player.id, code="break_started", source="user", title="You're taking a break",
                 change="Rest plans until you're back", expected="No prompts or calls. Everything you’ve built stays.")
    emit(db, player.id, "break.started", "player", player.id, {"days": days})


def end_break(db: Session, player: m.Player) -> None:
    db.refresh(player, with_for_update=True)
    today = local_date(player.timezone)
    row = current_break(db, player.id, today)
    if row is None:
        return
    if row.starts_on == today:
        db.delete(row)
    else:
        row.ends_on = today - timedelta(days=1)
    db.flush()
    emit(db, player.id, "break.ended", "player", player.id, {"ended_by": "user"})


def welcome_back(db: Session, player: m.Player, plan: dict) -> dict | None:
    """After a break, or 14 days without activity: one small quest, and nothing about what was missed."""
    today = local_date(player.timezone)
    F, P = m.QuestFeedback, m.PracticeSession
    last_quest = db.execute(select(F.local_date, m.Quest.attribute).join(m.Quest, m.Quest.id == F.quest_id)
                            .where(F.player_id == player.id).order_by(F.created_at.desc()).limit(1)).first()
    practice = db.scalar(select(func.max(P.local_date)).where(P.player_id == player.id, P.completed_at.is_not(None)))
    last = max(d for d in (last_quest[0] if last_quest else None, practice, started_on(player)) if d)
    gap = (today - last).days
    after_break = db.scalar(select(m.Break.id).where(m.Break.player_id == player.id, m.Break.ends_on >= last,
                                                     m.Break.ends_on < today).limit(1))
    if gap < 3 or not (after_break or gap >= AWAY_DAYS):      # a 1-2 day gap is Recovery mode's job
        return None
    dismissed = db.get(m.InsightDismissal, (player.id, "welcome_back"))
    if dismissed and dismissed.dismissed_until >= today:
        return None
    lane = last_quest[1] if last_quest else None
    small = min((i["quest"] for i in plan["items"] if i["quest"]["status"] == "planned"),
                key=lambda q: (q["attribute"] != lane, q["minimum_minutes"]), default=None)
    return {"quest": small}
