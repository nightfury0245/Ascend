"""The emblem (CHAR-01) and the surprise titles (CHAR-03). Both only ever add; nothing here is scored or taken away."""
from __future__ import annotations

from dataclasses import dataclass

EMBLEM_DAYS = (0, 1, 7, 30, 180, 365)       # days with at least one cleared quest


def emblem_stage(days: int) -> int:
    return max(i for i, need in enumerate(EMBLEM_DAYS) if days >= need)


@dataclass(frozen=True)
class SurpriseTitle:
    code: str
    title: str
    description: str
    lanes: tuple[str, ...]          # cleared quests in these lanes make it true
    need: int = 3


# Given at the start of a new main quest. Never announced, never listed before they are given.
SURPRISES: tuple[SurpriseTitle, ...] = (
    SurpriseTitle("keeper_of_word", "Keeper of Word", "You did what you said you would, for people who were counting on it.", ("relationships", "work")),
    SurpriseTitle("steady_flame", "Steady Flame", "You looked after yourself, and kept something warm going.", ("body", "mind")),
    SurpriseTitle("open_book", "Open Book", "You stayed curious.", ("learning",)),
    SurpriseTitle("clear_eyes", "Clear Eyes", "You looked at your money as it is.", ("money",)),
    SurpriseTitle("open_door", "Open Door", "You made room for people.", ("relationships",), 8),
    SurpriseTitle("maker", "Maker", "You put something into the world.", ("work", "learning"), 12),
)


def next_surprise(cleared_by_lane: dict[str, int], have: set[str]) -> SurpriseTitle | None:
    """The unowned title that fits best, or None. Silence is fine and is never explained."""
    fits = [(sum(cleared_by_lane.get(k, 0) for k in t.lanes) / t.need, -i, t) for i, t in enumerate(SURPRISES)
            if t.code not in have and sum(cleared_by_lane.get(k, 0) for k in t.lanes) >= t.need]
    return max(fits)[2] if fits else None
