"""Auditable corrections of past rewards. History is never deleted or rewritten: each wrong award gets one
`reversal:` ledger entry that offsets it, and the evidence it created is marked unverified.

Run once after deploying migration 0005 (safe to run again; it changes nothing the second time):

    python -m app.services.corrections

Correction 2026-11-10 (docs/vision/ACTIVATION_CORRECTION_2026-11-10.md): the retired setup mission
"Name your next skill" (`activation.career`) earned XP and Career evidence. Setup is not progress.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timeutil import local_date, utcnow
from app.db import models as m
from app.domain.catalogue import RETIRED_ACTIVATION_KEYS
from app.services import progression as prog
from app.services.common import log_decision

REASON = "Correction: a setup step was rewarded in error"


def reversal_key(award_key: str) -> str:
    return f"reversal:{award_key}"


def reverse_setup_awards(db: Session) -> dict:
    """Offset every positive award from a retired setup mission. Idempotent: a reversal's key is unique."""
    quests = db.scalars(select(m.Quest).where(m.Quest.template_key.in_(RETIRED_ACTIVATION_KEYS))).all()
    reversed_xp, players, unverified = 0, set(), 0
    for q in quests:
        player = db.get(m.Player, q.player_id)
        day, now = local_date(player.timezone), utcnow()
        touched = False
        for row in db.scalars(select(m.XpLedger).where(m.XpLedger.quest_id == q.id, m.XpLedger.amount > 0,
                                                       ~m.XpLedger.idempotency_key.like("reversal:%"))).all():
            key = reversal_key(row.idempotency_key)
            if db.scalar(select(m.XpLedger.id).where(m.XpLedger.player_id == q.player_id, m.XpLedger.idempotency_key == key)):
                continue
            db.add(m.XpLedger(player_id=q.player_id, idempotency_key=key, amount=-row.amount, attribute=row.attribute,
                              quest_id=q.id, skill_id=row.skill_id, reason=REASON,
                              breakdown=[["Setup is not progress; this offsets the earlier award", f"-{row.amount}"],
                                         ["Total", f"-{row.amount} XP"]], occurred_at=now, local_date=day))
            reversed_xp += row.amount
            touched = True
        for e in db.scalars(select(m.Evidence).where(m.Evidence.quest_id == q.id, m.Evidence.verified.is_(True))).all():
            e.verified = False   # kept for the record; no longer counts as lane evidence
            unverified += 1
            touched = True
        if q.status in ("planned", "in_progress", "paused"):
            q.status = "cancelled"
            touched = True
        if touched:
            db.flush()
            log_decision(db, q.player_id, code="reward_correction", source="progression", attribute=q.attribute,
                         title=f"Corrected: “{q.title}” no longer counts toward progress",
                         reasons=["Naming or choosing is setup, not a real action. The award is offset; nothing is deleted."],
                         ref_type="quest", ref_id=q.id, at=now)
            prog.recompute(db, player, day, {q.attribute})
            players.add(q.player_id)
    db.flush()
    return {"quests": len(quests), "players_corrected": len(players), "xp_reversed": reversed_xp,
            "evidence_unverified": unverified}


if __name__ == "__main__":   # pragma: no cover - operator entry point
    from app.db.session import session_factory

    with session_factory()() as session:
        result = reverse_setup_awards(session)
        session.commit()
    print(result)
