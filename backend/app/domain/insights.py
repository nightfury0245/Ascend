"""Deterministic insights: neglect, consistency, repeated difficulty, unrealistic
estimates, unfinished goals, over-capacity and near-advance opportunities.

Every insight explains itself and suggests one action. Priorities decide what
counts as neglect, so the System never pushes artificial balance.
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
        threshold = cfg.neglect_days.get(a.priority.value)
        if threshold:
            since = a.last_evidence or a.tracked_since
            quiet = (today - since).days if since else None
            if quiet is not None and quiet >= threshold:
                when = f"{quiet} days" if a.last_evidence else f"the {quiet} days since you started"
                out.append(Insight("neglected_attribute", "warning", f"{name} has gone quiet",
                                   f"No {name} evidence for {when}. You set it to {a.priority.value.capitalize()}, "
                                   f"so the System checks in after {threshold} days.",
                                   f"Add one short {name} quest this week, or set {name} to Dormant if now isn't the time.",
                                   attribute=a.key, data={"days_quiet": quiet, "threshold": threshold}))
        if len(a.evidence_by_week) >= 3 and all(n > 0 for n in a.evidence_by_week[-3:]):
            out.append(Insight("consistent_progress", "positive", f"{name} is moving every week",
                               f"You recorded {name} evidence in each of the last 3 weeks "
                               f"({', '.join(str(n) for n in a.evidence_by_week[-3:])} items).",
                               "Keep the rhythm. The System will keep difficulty rising before volume.",
                               attribute=a.key))

    for s in skills:
        struggles = [r for r in s.recent if r[1] == QuestOutcome.NOT_CLEARED or r[2] == Feel.TOO_HARD]
        if len(struggles) >= 2:
            out.append(Insight("repeated_difficulty", "warning", f"{s.skill_name} keeps being hard",
                               f"{len(struggles)} of your last {len(s.recent)} {s.skill_name} quests weren't cleared or felt too hard.",
                               f"Drop one difficulty step and add a short review before the next {s.skill_name} quest.",
                               attribute=s.attribute, ref=s.skill_id))
        if s.estimate_ratio is not None and s.estimate_samples >= 3:
            if s.estimate_ratio >= 1.3:
                out.append(Insight("unrealistic_estimates", "info", f"{s.skill_name} takes longer than planned",
                                   f"{s.skill_name} quests take about {round(s.estimate_ratio * 100)}% of their estimate.",
                                   "The planner now uses your real timings for this skill.",
                                   attribute=s.attribute, ref=s.skill_id, data={"ratio": s.estimate_ratio}))
            elif s.estimate_ratio <= 0.7:
                out.append(Insight("unrealistic_estimates", "info", f"{s.skill_name} goes faster than planned",
                                   f"{s.skill_name} quests take about {round(s.estimate_ratio * 100)}% of their estimate.",
                                   "The planner shortens these estimates, freeing time for weaker areas.",
                                   attribute=s.attribute, ref=s.skill_id, data={"ratio": s.estimate_ratio}))
        if s.rule_fraction is not None and s.next_state_name and s.rule_fraction >= 0.8:
            out.append(Insight("near_advance", "positive", f"{s.skill_name} is close to {s.next_state_name}",
                               f"You've met {round(s.rule_fraction * 100)}% of the rule for {s.next_state_name}.",
                               f"One more clean {s.skill_name} session could advance it.",
                               attribute=s.attribute, ref=s.skill_id))

    for g in goals:
        if g.status != GoalStatus.ACTIVE:
            continue
        stale = g.last_progress is None or (today - g.last_progress).days >= 21
        if stale:
            out.append(Insight("unfinished_goal", "warning", f"“{g.title}” has stalled",
                               "No progress on this main quest for 21 days or more.",
                               "Break the next milestone into one small quest, or set the goal to Dormant.",
                               attribute=g.attribute, ref=g.id))
        if g.deadline and 0 <= (g.deadline - today).days <= 14 and g.milestones_total and \
                g.milestones_done / g.milestones_total < 0.5:
            out.append(Insight("deadline_risk", "warning", f"“{g.title}” is due soon",
                               f"Due in {(g.deadline - today).days} days with {g.milestones_done} of {g.milestones_total} milestones done.",
                               "Move the deadline, or let the planner give this quest priority for two weeks.",
                               attribute=g.attribute, ref=g.id))

    over = [d for d, m in planned_minutes_by_day.items() if today - timedelta(days=7) <= d < today and m > capacity_minutes]
    if len(over) >= 3:
        out.append(Insight("over_capacity", "warning", "Plans have been bigger than your capacity",
                           f"On {len(over)} of the last 7 days the plan exceeded your {capacity_minutes}-minute capacity.",
                           "Lower your daily capacity or let the System trim plans automatically."))
    recent = [d for d in days if today - timedelta(days=7) <= d.local_date < today]
    active = sum(1 for d in recent if d.active)
    if active >= 5:
        out.append(Insight("consistent_days", "positive", "A steady week",
                           f"You were active on {active} of the last 7 days.",
                           "Consistency is what moves skills. Keep the plan the same size."))
    return out
