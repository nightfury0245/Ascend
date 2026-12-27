"""Deterministic insights: consistency, estimates, capacity and what is close to advancing.

Every insight explains itself and suggests one action. None of them points out a gap, a
delay or a lane the Player hasn't touched: Ascend only adds (PRD "Rules for all four").
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from .catalogue import ATTRIBUTES
from .config import PlanningConfig
from .enums import AttributeKey, Feel, GoalStatus, Priority, QuestOutcome
from .progression import DayActivity


@dataclass(frozen=True)
class AttributeSnapshot:
    key: AttributeKey
    priority: Priority
    last_evidence: date | None
    evidence_by_week: tuple[int, ...] = ()   # oldest → newest, last item = current week
    tracked_since: date | None = None         # when the Player started; quiet time is never counted before it


@dataclass(frozen=True)
class SkillHistory:
    skill_id: str
    skill_name: str
    attribute: AttributeKey
    recent: tuple[tuple[date, QuestOutcome, Feel], ...] = ()   # within the last 14 days
    estimate_ratio: float | None = None
    estimate_samples: int = 0
    rule_fraction: float | None = None   # progress toward the next state, 0..1
    next_state_name: str | None = None


@dataclass(frozen=True)
class GoalSnapshot:
    id: str
    title: str
    attribute: AttributeKey
    status: GoalStatus
    last_progress: date | None
    deadline: date | None
    milestones_done: int
    milestones_total: int


@dataclass(frozen=True)
class Insight:
    code: str
    tone: str            # positive | info | warning
    title: str
    explanation: str
    recommendation: str
    attribute: AttributeKey | None = None
    ref: str | None = None
    data: dict = field(default_factory=dict)

    @property
    def key(self) -> str:
        return f"{self.code}:{self.ref or (self.attribute.value if self.attribute else '-')}"


def generate_insights(today: date, attributes: list[AttributeSnapshot], skills: list[SkillHistory],
                      goals: list[GoalSnapshot], days: list[DayActivity], planned_minutes_by_day: dict[date, int],
                      capacity_minutes: int, cfg: PlanningConfig | None = None) -> list[Insight]:
    cfg = cfg or PlanningConfig()
    out: list[Insight] = []

    for a in attributes:
        name = ATTRIBUTES[a.key].name
        if len(a.evidence_by_week) >= 3 and all(n > 0 for n in a.evidence_by_week[-3:]):
            out.append(Insight("consistent_progress", "positive", f"{name} is moving every week",
                               f"You recorded {name} evidence in each of the last 3 weeks "
                               f"({', '.join(str(n) for n in a.evidence_by_week[-3:])} items).",
                               "Keep the rhythm if it feels good.",
                               attribute=a.key))

    for s in skills:
        struggles = [r for r in s.recent if r[1] == QuestOutcome.NOT_CLEARED or r[2] == Feel.TOO_HARD]
        if len(struggles) >= 2:
            out.append(Insight("gentler_step", "info", f"A gentler step for {s.skill_name} is ready",
                               f"The next {s.skill_name} quests start a little smaller.",
                               "Open the quest and choose “Make it smaller” any time.", attribute=s.attribute, ref=s.skill_id))
        if s.estimate_ratio is not None and s.estimate_samples >= 3:
            if s.estimate_ratio >= 1.3:
                out.append(Insight("unrealistic_estimates", "info", f"{s.skill_name} takes longer than planned",
                                   f"{s.skill_name} quests take about {round(s.estimate_ratio * 100)}% of their estimate.",
                                   "The planner now uses your real timings for this skill.",
                                   attribute=s.attribute, ref=s.skill_id, data={"ratio": s.estimate_ratio}))
            elif s.estimate_ratio <= 0.7:
                out.append(Insight("unrealistic_estimates", "info", f"{s.skill_name} goes faster than planned",
                                   f"{s.skill_name} quests take about {round(s.estimate_ratio * 100)}% of their estimate.",
                                   "The planner shortens these estimates, so more fits.",
                                   attribute=s.attribute, ref=s.skill_id, data={"ratio": s.estimate_ratio}))
        if s.rule_fraction is not None and s.next_state_name and s.rule_fraction >= 0.8:
            out.append(Insight("near_advance", "positive", f"{s.skill_name} is close to {s.next_state_name}",
                               f"You've met {round(s.rule_fraction * 100)}% of the rule for {s.next_state_name}.",
                               f"One more clean {s.skill_name} session could advance it.",
                               attribute=s.attribute, ref=s.skill_id))

    over = [d for d, m in planned_minutes_by_day.items() if today - timedelta(days=7) <= d < today and m > capacity_minutes]
    if len(over) >= 3:
        out.append(Insight("lighter_plans", "info", "Your plans can be lighter",
                           "Your days have been full. A smaller plan leaves room for the rest of life.",
                           "Change the minutes that feel easy in Player, whenever you like."))
    recent = [d for d in days if today - timedelta(days=7) <= d.local_date < today]
    active = sum(1 for d in recent if d.active)
    if active >= 5:
        out.append(Insight("consistent_days", "positive", "A steady week",
                           f"You were active on {active} of the last 7 days.",
                           "Consistency is what moves skills. Keep the plan the same size."))
    return out
