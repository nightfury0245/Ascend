"""Progression service: applies the deterministic domain engine to persisted data.

All XP, levels, skill states, development scores, ranks and achievements are
computed here, in the backend, inside the caller's transaction.
"""
from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path

from sqlalchemy import distinct, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db import models as m
from app.domain import progression as pg
from app.domain.catalogue import ATTRIBUTES
from app.domain.config import PlanningConfig, ProgressionConfig
from app.domain.enums import ATTRIBUTE_ORDER, AttributeKey, EvidenceKind, HelpLevel, QuestOutcome, SkillState
from app.domain.errors import DuplicateAward
from app.services.common import emit, log_decision

STATE_NAMES = [s.name.capitalize() for s in SkillState]


@lru_cache
def configs() -> tuple[ProgressionConfig, PlanningConfig]:
    path = get_settings().engine_config_path
    if path and Path(path).exists():
        raw = json.loads(Path(path).read_text())
        return ProgressionConfig.from_overrides(raw.get("progression")), PlanningConfig.from_overrides(raw.get("planning"))
    return ProgressionConfig(), PlanningConfig()


def prog_cfg() -> ProgressionConfig:
    return configs()[0]


# ---------------------------------------------------------------- awards

def record_award(db: Session, player_id: uuid.UUID, award: pg.XPAward, *, attribute: str | None, reason: str,
                 at: datetime, day: date, quest_id: uuid.UUID | None = None, skill_id: uuid.UUID | None = None) -> int:
    """Insert one ledger row. A repeated idempotency key raises DuplicateAward and changes nothing."""
    if award.amount <= 0 and not award.lines:
        return 0
    try:
        with db.begin_nested():
            db.add(m.XpLedger(player_id=player_id, idempotency_key=award.idempotency_key, amount=award.amount,
                              attribute=attribute, quest_id=quest_id, skill_id=skill_id, reason=reason[:160],
                              breakdown=[list(line) for line in award.lines], occurred_at=at, local_date=day))
            db.flush()
    except IntegrityError:
        raise DuplicateAward("This reward was already granted.", key=award.idempotency_key)
    return award.amount


def try_bonus(db: Session, player_id: uuid.UUID, kind: str, ref: str, *, attribute: str | None, at: datetime,
              day: date, quest_id=None, skill_id=None) -> int:
    award = pg.bonus_award(kind, ref, prog_cfg())
    try:
        return record_award(db, player_id, award, attribute=attribute, reason=award.lines[0][0], at=at, day=day,
                            quest_id=quest_id, skill_id=skill_id)
    except DuplicateAward:
        return 0


def xp_earned_on(db: Session, player_id: uuid.UUID, day: date) -> int:
    return db.scalar(select(func.coalesce(func.sum(m.XpLedger.amount), 0))
                     .where(m.XpLedger.player_id == player_id, m.XpLedger.local_date == day)) or 0


def same_skill_completions_on(db: Session, player_id: uuid.UUID, skill_id: uuid.UUID, day: date) -> int:
    return db.scalar(select(func.count()).select_from(m.XpLedger).where(
        m.XpLedger.player_id == player_id, m.XpLedger.skill_id == skill_id, m.XpLedger.local_date == day,
        m.XpLedger.idempotency_key.like("quest:%"))) or 0


# ---------------------------------------------------------------- skills

def _to_domain(e: m.Evidence) -> pg.Evidence:
    return pg.Evidence(str(e.id), str(e.skill_id), EvidenceKind(e.kind), e.occurred_at, e.local_date,
                       QuestOutcome(e.outcome) if e.outcome else None, e.difficulty,
                       HelpLevel(e.help) if e.help else None, e.verified)


def skill_evidence(db: Session, skill: m.Skill) -> list[m.Evidence]:
    ids = [skill.id] + list(db.scalars(select(m.Skill.id).where(m.Skill.parent_id == skill.id)))
    return list(db.scalars(select(m.Evidence).where(m.Evidence.skill_id.in_(ids)).order_by(m.Evidence.occurred_at.desc())))


def evaluate(db: Session, skill: m.Skill, now: datetime) -> pg.SkillEvaluation:
    ev = [_to_domain(e) for e in skill_evidence(db, skill)]
    return pg.evaluate_skill_state(SkillState(skill.verified_state), ev, now, prog_cfg())


def advance_skill(db: Session, player: m.Player, skill: m.Skill, now: datetime, day: date) -> list[dict]:
    """Re-evaluate a skill (and its parent). Returns the state changes it caused."""
    changes: list[dict] = []
    target: m.Skill | None = skill
    while target is not None:
        result = evaluate(db, target, now)
        if result.advanced:
            old = target.verified_state
            target.verified_state = int(result.state)
            if target.awakened_at is None:
                target.awakened_at = now
            proof = describe_progress(result, previous_rule=True, db=db, skill=target, now=now)
            db.add(m.SkillStateHistory(player_id=player.id, skill_id=target.id, from_state=old, to_state=int(result.state),
                                       occurred_at=now, reason=proof))
            if target is skill:   # bonus only for the skill the evidence credits, from Practicing upwards
                for s in range(max(old + 1, int(SkillState.PRACTICING)), int(result.state) + 1):
                    try_bonus(db, player.id, "skill_advance", f"{target.id}:{s}", attribute=target.attribute, at=now,
                              day=day, skill_id=target.id)
            log_decision(db, player.id, code="skill_advanced", source="progression", attribute=target.attribute,
                         title=f"{target.name} advanced to {STATE_NAMES[int(result.state)]}",
                         change=f"{STATE_NAMES[old]} → {STATE_NAMES[int(result.state)]}", reasons=[proof],
                         expected="Quests for this skill move up a step in difficulty, not volume",
                         ref_type="skill", ref_id=target.id, at=now)
            target.current_difficulty = min(5, max(target.current_difficulty, int(result.state) - 1))
            changes.append({"skill_id": str(target.id), "skill": target.name, "attribute": target.attribute,
                            "from": STATE_NAMES[old], "to": STATE_NAMES[int(result.state)], "proof": proof})
            emit(db, player.id, "skill.advanced", "skill", target.id, {"to": int(result.state)})
        target = db.get(m.Skill, target.parent_id) if target.parent_id else None
    return changes


def describe_progress(result: pg.SkillEvaluation, *, previous_rule: bool = False, db=None, skill=None, now=None) -> str:
    if previous_rule:
        rule = next((r for r in prog_cfg().skill_rules if r.target == result.state), None)
        return f"Rule met: {pg.describe_rule(rule)}." if rule else "Evidence met the rule."
    if result.next_rule is None:
        return "Top of the ladder."
    nr = result.next_rule
    return f"{nr.have} of {nr.need}: {nr.description}"


def next_rule(db: Session, skill: m.Skill, now: datetime) -> dict | None:
    r = evaluate(db, skill, now).next_rule
    if r is None:
        return None
    return {"target": STATE_NAMES[int(r.target)], "have": r.have, "need": r.need, "rule": r.description,
            "fraction": round(r.fraction, 2)}


# ---------------------------------------------------------------- recompute

def recompute(db: Session, player: m.Player, day: date, attributes: set[str] | None = None) -> dict:
    """Recompute cached progress for the Player and (some) attributes, and upsert today's snapshot."""
    cfg = prog_cfg()
    keys = attributes or {a.value for a in ATTRIBUTE_ORDER}
    result: dict = {"attributes": {}}
    for key in keys:
        xp = db.scalar(select(func.coalesce(func.sum(m.XpLedger.amount), 0)).where(
            m.XpLedger.player_id == player.id, m.XpLedger.attribute == key)) or 0
        states = db.scalars(select(m.Skill.verified_state).where(
            m.Skill.player_id == player.id, m.Skill.attribute == key, m.Skill.parent_id.is_(None),
            m.Skill.archived_at.is_(None), m.Skill.is_private.is_(False)))
        dev = pg.development_score([SkillState(s) for s in states], len(ATTRIBUTES[AttributeKey(key)].skills))
        last = db.scalar(select(func.max(m.Evidence.local_date)).join(m.Skill, m.Skill.id == m.Evidence.skill_id).where(
            m.Evidence.player_id == player.id, m.Skill.attribute == key, m.Skill.is_private.is_(False)))
        lvl = pg.attribute_level(xp, cfg)
        ap = db.get(m.AttributeProgress, (player.id, key)) or m.AttributeProgress(player_id=player.id, attribute=key)
        before = {"level": ap.level or 1, "development": ap.development_score or 0}
        ap.xp, ap.level, ap.development_score, ap.last_evidence_date = xp, lvl.level, dev, last
        db.add(ap)
        db.execute(insert(m.ProgressSnapshot).values(player_id=player.id, local_date=day, attribute=key,
                                                     development_score=dev, xp=xp, level=lvl.level)
                   .on_conflict_do_update(index_elements=["player_id", "local_date", "attribute"],
                                          set_={"development_score": dev, "xp": xp, "level": lvl.level}))
        result["attributes"][key] = {"level": {"before": before["level"], "after": lvl.level},
                                     "development": {"before": before["development"], "after": dev}}
    total = db.scalar(select(func.coalesce(func.sum(m.XpLedger.amount), 0)).where(m.XpLedger.player_id == player.id)) or 0
    plvl = pg.player_level(total, cfg)
    rank = rank_status(db, player.id)
    pp = db.get(m.PlayerProgress, player.id) or m.PlayerProgress(player_id=player.id)
    result["player"] = {"level": {"before": pp.level or 1, "after": plvl.level}, "rank": {"before": pp.rank or "E", "after": rank.rank.value}}
    if pp.rank and pp.rank != rank.rank.value:
        log_decision(db, player.id, code="rank_up", source="progression", title=f"Rank {rank.rank.value} reached",
                     change=f"{pp.rank} → {rank.rank.value}", reasons=["Trials cleared across attributes, with real-stakes proof"])
    pp.total_xp, pp.level, pp.rank = total, plvl.level, rank.rank.value
    db.add(pp)
    db.flush()
    return result


def rank_status(db: Session, player_id: uuid.UUID) -> pg.RankStatus:
    rows = db.execute(select(m.Skill.attribute, func.count()).select_from(m.Evidence).join(m.Skill, m.Skill.id == m.Evidence.skill_id)
                      .where(m.Evidence.player_id == player_id, m.Evidence.kind == "trial", m.Evidence.verified.is_(True))
                      .group_by(m.Skill.attribute)).all()
    proofs = db.scalar(select(func.count()).select_from(m.Evidence).where(
        m.Evidence.player_id == player_id, m.Evidence.kind == "proof", m.Evidence.verified.is_(True))) or 0
    return pg.compute_rank({AttributeKey(a): n for a, n in rows}, proofs, prog_cfg())


# ---------------------------------------------------------------- achievements

def player_stats(db: Session, player_id: uuid.UUID, day: date) -> pg.PlayerStats:
    week = day - timedelta(days=6)
    Q, F, E, S = m.Quest, m.QuestFeedback, m.Evidence, m.Skill
    return pg.PlayerStats(
        quests_cleared=db.scalar(select(func.count()).select_from(Q).where(Q.player_id == player_id, Q.status == "done", Q.outcome == "cleared")) or 0,
        daily_clears=db.scalar(select(func.count()).select_from(m.XpLedger).where(m.XpLedger.player_id == player_id, m.XpLedger.idempotency_key.like("daily_clear:%"))) or 0,
        active_days_last_7=db.scalar(select(func.count(distinct(F.local_date))).where(F.player_id == player_id, F.local_date >= week, F.local_date <= day)) or 0,
        skills_capable_or_above=db.scalar(select(func.count()).select_from(S).where(S.player_id == player_id, S.verified_state >= 4)) or 0,
        attributes_with_evidence_last_7=db.scalar(select(func.count(distinct(S.attribute))).select_from(E).join(S, S.id == E.skill_id).where(
            E.player_id == player_id, E.local_date >= week, E.local_date <= day, E.kind != "pattern")) or 0,
        returns_after_break=db.scalar(select(func.count()).select_from(E).join(S, S.id == E.skill_id).where(
            E.player_id == player_id, E.kind == "pattern", S.key == "resilience")) or 0,
        trials_cleared=db.scalar(select(func.count()).select_from(E).where(E.player_id == player_id, E.kind == "trial")) or 0,
        goals_completed=db.scalar(select(func.count()).select_from(m.Goal).where(m.Goal.player_id == player_id, m.Goal.completed_at.isnot(None))) or 0,
        honest_not_cleared=db.scalar(select(func.count()).select_from(F).where(F.player_id == player_id, F.outcome == "not_cleared")) or 0,
    )


def check_achievements(db: Session, player: m.Player, now: datetime, day: date) -> list[dict]:
    have = set(db.scalars(select(m.Achievement.code).where(m.Achievement.player_id == player.id)))
    new = pg.new_achievements(player_stats(db, player.id, day), have)
    out = []
    for a in new:
        db.add(m.Achievement(player_id=player.id, code=a.code, unlocked_at=now))
        emit(db, player.id, "achievement.unlocked", "achievement", a.code)
        out.append({"code": a.code, "title": a.title, "description": a.description,
                    "attribute": a.attribute.value if a.attribute else None})
    if new:
        player.title = new[-1].title
    return out


def achievements_view(db: Session, player_id: uuid.UUID) -> list[dict]:
    have = {a.code: a.unlocked_at for a in db.scalars(select(m.Achievement).where(m.Achievement.player_id == player_id))}
    return [{"code": a.code, "title": a.title, "description": a.description,
             "attribute": a.attribute.value if a.attribute else None,
             "unlocked_at": have[a.code].isoformat() if a.code in have else None} for a in pg.ACHIEVEMENTS]


# ---------------------------------------------------------------- Character patterns

def record_patterns(db: Session, player: m.Player, history: list[pg.DayActivity], day: date, now: datetime) -> list[dict]:
    """Write Character pattern evidence for `day` (once per skill per day) and re-evaluate those skills."""
    changes: list[dict] = []
    for p in pg.character_patterns(history, day, PlanningConfig().recovery_gap_days):
        skill = db.scalars(select(m.Skill).where(m.Skill.player_id == player.id, m.Skill.attribute == "character",
                                                 m.Skill.key == p.skill_key)).first()
        if skill is None:
            continue
        exists = db.scalar(select(m.Evidence.id).where(m.Evidence.player_id == player.id,
                                                      m.Evidence.idempotency_key == p.idempotency_key))
        if exists:
            continue
        db.add(m.Evidence(player_id=player.id, skill_id=skill.id, kind="pattern", occurred_at=now, local_date=day,
                          outcome="cleared", difficulty=p.difficulty, verified=True, note=p.note,
                          idempotency_key=p.idempotency_key))
        db.flush()
        changes += advance_skill(db, player, skill, now, day)
    return changes
