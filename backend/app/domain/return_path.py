"""The way back to a Strong lane (ADAPT-03). Pure rules; starting values to test, not research findings.

Follow their energy, attach the next focus quest to something they already do, start it very small, and grow it only
after a yes. "Not today" makes the next one smaller and costs nothing. After three at the smallest size, ask.
"""
from __future__ import annotations

from dataclasses import dataclass

RETURN_PATH_VERSION = "return-1"
STEPS = (2, 10, 20)
QUIET_DAYS = 7              # a Strong lane with nothing cleared this long …
ENJOYING_CLEARED = 2        # … while another lane has at least this many
ASK_AFTER = 3               # "Not today" answers in a row at the smallest size


@dataclass(frozen=True)
class LaneWeek:
    attribute: str
    priority: str
    cleared: int            # in the last QUIET_DAYS
    strong_days: int        # days the lane has been Strong (capped by days since the Player started)


def should_start(lanes: list[LaneWeek], *, on_break: bool, enabled: bool) -> tuple[str, str] | None:
    """(lane to return to, lane they are enjoying), or None."""
    if on_break or not enabled:
        return None
    enjoying = max((x for x in lanes if x.cleared >= ENJOYING_CLEARED), key=lambda x: x.cleared, default=None)
    if enjoying is None:
        return None
    for x in lanes:
        if x.priority == "focus" and x.cleared == 0 and x.strong_days >= QUIET_DAYS and x.attribute != enjoying.attribute:
            return x.attribute, enjoying.attribute
    return None


def ladder(full_minutes: int) -> tuple[int, ...]:
    return tuple(s for s in STEPS if s < full_minutes) + (full_minutes,)


def minutes(step: int, full_minutes: int) -> int:
    rungs = ladder(full_minutes)
    return rungs[min(step, len(rungs) - 1)]


def is_full(step: int, full_minutes: int) -> bool:
    return step >= len(ladder(full_minutes)) - 1


def on_clear(step: int, full_minutes: int) -> tuple[int, str]:
    """(next step, status)."""
    return (step, "returned") if is_full(step, full_minutes) else (step + 1, "active")


def on_not_today(step: int, count: int, full_minutes: int) -> tuple[int, int, str]:
    """(next step, answers in a row at the smallest size, status)."""
    if step > 0:
        return (0 if is_full(step, full_minutes) else step - 1), 0, "active"
    count += 1
    return 0, count, "asked" if count >= ASK_AFTER else "active"


def wording(step: int, full_minutes: int, base: str) -> tuple[str, str]:
    """(title, one line) for the shaped quest."""
    m = minutes(step, full_minutes)
    if is_full(step, full_minutes):
        return base, "You know where you are now. Take it at your own pace."
    if step == 0:
        return f"Open “{base}”"[:160], "Just open it. Two minutes, then stop or go on, whichever you like."
    if step == 1:
        return f"{m} minutes on “{base}”"[:160], "Enough to find your place in it."
    return f"{m} minutes on “{base}”"[:160], "One small part, start to finish."
