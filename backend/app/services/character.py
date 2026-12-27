"""Character, celebrated through what the Player does: the emblem, one quiet line, surprise titles and kept moments."""
from __future__ import annotations

from datetime import date

from sqlalchemy import distinct, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.timeutil import utcnow
from app.db import models as m
from app.domain import character as ch
from app.domain import whispers
from app.services.common import emit, owned

DEFAULT_TITLE = "Newly awakened"


def days_shown_up(db: Session, player_id) -> int:
    F = m.QuestFeedback
    return db.scalar(select(func.count(distinct(F.local_date))).where(F.player_id == player_id, F.outcome.in_(("cleared", "partial")))) or 0


def emblem(db: Session, player_id) -> dict:
    return {"stage": ch.emblem_stage(days_shown_up(db, player_id))}


def _open(skill: m.Skill | None, parent: m.Skill | None) -> bool:
    return not any(s is not None and (s.is_private or s.is_sensitive) for s in (skill, parent))


def after_quest(db: Session, player: m.Player, q: m.Quest, skill: m.Skill | None, day: date, note: str | None, help_card: bool) -> str | None:
    """Keep the Player's own words, and return today's one line, or None. None is never explained."""
    parent = db.get(m.Skill, skill.parent_id) if skill is not None and skill.parent_id else None
    if help_card or not _open(skill, parent):
        return None
    if note and q.outcome in ("cleared", "partial"):
        db.add(m.CharacterMoment(player_id=player.id, kind="kept", note=note.strip()[:300], quest_id=q.id, local_date=day))
    if q.outcome != "cleared" or not player.quiet_lines:
        return None
    line = whispers.pick(q.template_key, q.attribute, (parent or skill).key if skill else None)
    M = m.CharacterMoment
    if line is None or db.scalar(select(M.id).where(M.player_id == player.id, M.kind == "whisper", M.line_key == line[0], M.hidden_at.is_not(None)).limit(1)):
        return None
    try:
        with db.begin_nested():             # the unique index allows one a day, even for two clears at once
            db.add(M(player_id=player.id, kind="whisper", line_key=line[0], quest_id=q.id, local_date=day))
            db.flush()
    except IntegrityError:
        return None
    return line[1]


def kept_moment(db: Session, player: m.Player, week: date) -> dict | None:
    """One of the Player's own notes for a recap, a different one each week."""
    if not player.quiet_lines:
        return None
    M = m.CharacterMoment
    rows = db.scalars(select(M).where(M.player_id == player.id, M.kind == "kept", M.hidden_at.is_(None)).order_by(M.local_date, M.created_at)).all()
    for r in rows[week.isocalendar().week % len(rows):] + rows if rows else []:
        q = db.get(m.Quest, r.quest_id) if r.quest_id else None
        sk = db.get(m.Skill, q.skill_id) if q and q.skill_id else None
        if _open(sk, db.get(m.Skill, sk.parent_id) if sk and sk.parent_id else None):      # it may have been made private since
            return {"id": str(r.id), "note": r.note, "date": r.local_date.isoformat()}
    return None


def hide(db: Session, player: m.Player, moment_id: str) -> None:
    row = owned(db, m.CharacterMoment, moment_id, player.id, "Moment")
    row.hidden_at = row.hidden_at or utcnow()


def surprise(db: Session, player: m.Player, day: date) -> dict | None:
    """A title the System gives at the start of a new main quest, when one is true."""
    F, Q = m.QuestFeedback, m.Quest
    cleared = dict(db.execute(select(Q.attribute, func.count()).join(F, F.quest_id == Q.id).where(
        F.player_id == player.id, F.outcome == "cleared").group_by(Q.attribute)).all())
    have = set(db.scalars(select(m.Achievement.code).where(m.Achievement.player_id == player.id)))
    t = ch.next_surprise(cleared, have)
    if t is None:
        return None
    db.add(m.Achievement(player_id=player.id, code=t.code, unlocked_at=utcnow()))
    db.add(m.CharacterMoment(player_id=player.id, kind="title", line_key=t.code, local_date=day))
    if player.title == DEFAULT_TITLE:       # never replaces a title the Player chose to show
        player.title = t.title
    emit(db, player.id, "achievement.unlocked", "achievement", t.code)
    return {"code": t.code, "title": t.title, "description": t.description}
