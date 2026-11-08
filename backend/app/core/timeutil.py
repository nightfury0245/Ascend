"""Time helpers. Persist UTC; compute the Player's local date server-side."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.domain.errors import ValidationFailed


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def zone(tz: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValidationFailed(f"Unknown timezone {tz!r}. Use an IANA name such as Asia/Kolkata.")


def local_now(tz: str, now: datetime | None = None) -> datetime:
    return (now or utcnow()).astimezone(zone(tz))


def local_date(tz: str, now: datetime | None = None) -> date:
    return local_now(tz, now).date()


def local_day_bounds_utc(tz: str, day: date) -> tuple[datetime, datetime]:
    z = zone(tz)
    start = datetime.combine(day, time(0), z)
    end = datetime.combine(day + timedelta(days=1), time(0), z)
    return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


def started_on(player) -> date | None:
    """The Player's first local day (onboarding). Neglect is never counted before it."""
    at = getattr(player, "onboarding_completed_at", None)
    return local_date(player.timezone, at) if at else None
