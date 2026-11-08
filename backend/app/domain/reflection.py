"""Daily reflection: a deterministic summary the Player reviews and annotates."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .catalogue import ATTRIBUTES
from .enums import AttributeKey, Blocker, QuestOutcome
from .feedback import Adaptation
from .insights import Insight


@dataclass(frozen=True)
class CompletedQuest:
    title: str
    attribute: AttributeKey
    outcome: QuestOutcome
    xp: int
    learning: str | None = None


@dataclass(frozen=True)
class DailySummary:
    local_date: date
    completed: tuple[CompletedQuest, ...]
    xp_total: int
    attributes_touched: tuple[AttributeKey, ...]
    evidence_count: int
    challenges: tuple[str, ...]
    learnings: tuple[str, ...]
    insights: tuple[Insight, ...]
    recommendations: tuple[str, ...]
    headline: str


_BLOCKER_TEXT = {
    Blocker.TOO_DIFFICULT: "a quest was too difficult",
    Blocker.NOT_ENOUGH_TIME: "you ran out of time",
    Blocker.ESTIMATE_OFF: "an estimate was off",
    Blocker.LOW_ENERGY: "energy was low",
    Blocker.INTERRUPTED: "you were interrupted",
    Blocker.MISSING_PREREQUISITE: "a prerequisite was missing",
    Blocker.LOST_INTEREST: "a quest lost your interest",
    Blocker.EXTERNAL_EVENT: "something outside your control came up",
}


def build_daily_summary(day: date, completed: list[CompletedQuest], evidence_count: int,
                        blockers: list[Blocker], adaptations: list[Adaptation], insights: list[Insight]) -> DailySummary:
    cleared = [c for c in completed if c.outcome != QuestOutcome.NOT_CLEARED]
    touched = tuple(dict.fromkeys(c.attribute for c in cleared))
    challenges = tuple(dict.fromkeys(_BLOCKER_TEXT[b] for b in blockers))
    learnings = tuple(c.learning for c in completed if c.learning)
    recs = tuple(dict.fromkeys([a.message for a in adaptations] + [i.recommendation for i in insights if i.tone == "warning"][:2]))
    if not completed:
        headline = "A quiet day. Nothing is owed; tomorrow's plan starts fresh."
    elif touched:
        names = " and ".join(ATTRIBUTES[a].name for a in touched) if len(touched) <= 2 else \
            ", ".join(ATTRIBUTES[a].name for a in touched[:-1]) + f" and {ATTRIBUTES[touched[-1]].name}"
        headline = f"You moved {names} forward today."
    else:
        headline = "You showed up and recorded it honestly. That counts."
    return DailySummary(day, tuple(completed), sum(c.xp for c in completed), touched, evidence_count,
                        challenges, learnings, tuple(insights), recs, headline)
