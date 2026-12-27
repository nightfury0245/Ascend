"""The weekly lane check (ADAPT-01): offers a change of strength from what the Player did. It never changes one itself.

It reads lane activity only, never age or an inferred life stage. A Strong lane with little happening gets no
message at all; it starts the way back instead (domain/return_path.py).
"""
from __future__ import annotations

from dataclasses import dataclass

from .catalogue import ATTRIBUTES
from .enums import ATTRIBUTE_ORDER, PRIORITY_ORDER, STRENGTH, AttributeKey

LANE_CHECK_VERSION = "lane-check-1"
WINDOW_DAYS = 14
MIN_DAYS_SINCE_START = 14
RISING_CLEARED = 4
MAX_PER_WEEK = 2
SNOOZE_DAYS = 28


@dataclass(frozen=True)
class LaneActivity:
    attribute: str
    priority: str
    cleared: int = 0      # quests cleared in the window
    created: int = 0      # quests or custom skills the Player made in the window


@dataclass(frozen=True)
class LaneOffer:
    attribute: str
    rule: str
    from_priority: str
    to_priority: str
    reason: str


def check(activity: list[LaneActivity], *, days_since_start: int, on_break: bool, blocked: set[str] = frozenset()) -> list[LaneOffer]:
    """`blocked`: lanes with an offer waiting, or one dismissed within the snooze."""
    if on_break or days_since_start < MIN_DAYS_SINCE_START:
        return []
    by = {a.attribute: a for a in activity}
    rising, waking = [], []
    for key in (a.value for a in ATTRIBUTE_ORDER):
        a = by.get(key)
        if a is None or key in blocked:
            continue
        name = ATTRIBUTES[AttributeKey(key)].name
        if a.priority in ("maintain", "grow") and a.cleared >= RISING_CLEARED:
            up = PRIORITY_ORDER[PRIORITY_ORDER.index(a.priority) + 1]
            rising.append(LaneOffer(key, "rising", a.priority, up,
                                    f"You cleared {a.cleared} quests here in the last {WINDOW_DAYS} days. "
                                    f"Turn it up from {STRENGTH[a.priority]} to {STRENGTH[up]}?"))
        elif a.priority == "dormant" and a.created:
            waking.append(LaneOffer(key, "waking", "dormant", "maintain", f"You added something to {name}. Give it a small share of your week?"))
    return (rising + waking)[:MAX_PER_WEEK]
