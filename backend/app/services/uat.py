"""Testing tools, mounted only when UAT_TOOLS is on (never in production): let a tester see tomorrow today.

Rather than faking the clock, every date this Player's own records hold moves back, so "today" becomes a new day and
rollover runs exactly as it would overnight. A one-day step stays inside the same week; a seven-day step starts a new
one, which is when small weekly quests renew and the lane check runs.
"""
from __future__ import annotations

from sqlalchemy import Date, DateTime, text, update
from sqlalchemy.orm import Session

from app.db import models as m
from app.services import planning

SKIP = {"auth_sessions", "refresh_tokens", "devices", "idempotency_keys", "players"}
FUTURE_PROOF = ("expires_at",)


def skip_ahead(db: Session, player: m.Player, days: int) -> None:
    """`days` is 1 or 7."""
    db.refresh(player, with_for_update=True)
    for t in m.Base.metadata.sorted_tables:
        if t.name in SKIP and t.name != "players":
            continue
        if t.name == "players":
            where = t.c.id == player.id
        elif "player_id" in t.c:
            where = t.c.player_id == player.id
        elif t.name == "plan_items":
            plans = m.Base.metadata.tables["daily_plans"]
            where = t.c.plan_id.in_(plans.select().with_only_columns(plans.c.id).where(plans.c.player_id == player.id))
        else:
            continue
        stamps = {c.name: c - text(f"interval '{int(days)} days'") for c in t.c
                  if isinstance(c.type, DateTime) and c.name not in FUTURE_PROOF and c.name != "updated_at"}
        if "updated_at" in t.c:
            stamps["updated_at"] = t.c.updated_at - text(f"interval '{int(days)} days'")
        dates = [c for c in t.c if isinstance(c.type, Date) and (c.name != "week_of" or days == 7)]
        if stamps:
            db.execute(update(t).where(where).values(stamps))
        if dates:       # in two steps, so a unique (player, day) never collides half-way
            db.execute(update(t).where(where).values({c.name: c - (10000 + days) for c in dates}))
            db.execute(update(t).where(where).values({c.name: c + 10000 for c in dates}))
    db.flush()
    db.expire_all()
    planning.ensure_rollover(db, player)
