"""Observed events only: no inferred gaze, attention, motivation or total time spent."""
from collections import Counter
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timeutil import utcnow
from app.db import models as m


def summary(db: Session, player: m.Player, days: int) -> dict:
    since = utcnow() - timedelta(days=days)
    events = db.scalars(select(m.InteractionEvent).where(m.InteractionEvent.player_id == player.id,
        m.InteractionEvent.received_at >= since).order_by(m.InteractionEvent.received_at, m.InteractionEvent.sequence)).all()
    support = db.scalars(select(m.SupportDecision).where(m.SupportDecision.player_id == player.id,
        m.SupportDecision.created_at >= since)).all()
    feedback = db.scalars(select(m.QuestFeedback).where(m.QuestFeedback.player_id == player.id,
        m.QuestFeedback.created_at >= since)).all()
    return {"version": "observed-journey-v1", "since": since.isoformat(), "events": len(events),
            "event_counts": dict(Counter(e.event_name for e in events)),
            "screen_event_counts": dict(Counter(e.screen_id for e in events)),
            "cta_event_counts": dict(Counter(e.cta_id for e in events if e.cta_id)),
            "support_actions": dict(Counter(s.decision["action"] for s in support)),
            "outcomes": dict(Counter(f.outcome for f in feedback)),
            "self_reported_minutes": sum(f.actual_minutes for f in feedback),
            "explicit_engagement_ratings": [f.engagement for f in feedback if f.engagement_explicit],
            "limits": ["Events show recorded actions, not where someone looked.",
                       "Missing events are not proof of abandonment.",
                       "Minutes are completion self-reports, not measured attention or total app usage."]}
