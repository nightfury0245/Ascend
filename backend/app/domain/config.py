"""Configurable constants for progression and planning.

Every number that shapes XP, levels, ranks or plans lives here, so tuning never
requires touching engine code. The API layer may load overrides from the
database or environment and pass them in; engines never read global state.
"""
from __future__ import annotations

from dataclasses import dataclass, field, fields, replace
from typing import Any

from .enums import BlockCategory, Priority, QuestKind, SkillState


@dataclass(frozen=True)
class SkillRule:
    """Evidence needed to reach a target state (see progression.evaluate_skill_state).

    An evidence item qualifies when it is cleared, its difficulty is at least
    `min_difficulty`, and its help level is at most `max_help` (0 none, 1 hint,
    2 solution). The rule looks at the most recent `window` qualifying-or-not
    attempts (by default all attempts in `within_days`).
    """

    target: SkillState
    required: int                 # qualifying items needed
    within_days: int              # look-back window
    min_difficulty: int = 1
    max_help: int = 2
    distinct_days: int = 1        # qualifying items must fall on at least this many days
    last_n_attempts: int | None = None  # if set, "required of the last N attempts"
    proofs: int = 0               # EvidenceKind.PROOF items needed (any time)
    trials: int = 0               # EvidenceKind.TRIAL items needed (any time)


DEFAULT_SKILL_RULES: tuple[SkillRule, ...] = (
    SkillRule(SkillState.AWARE, required=1, within_days=365),
    SkillRule(SkillState.LEARNING, required=2, within_days=60),
    SkillRule(SkillState.PRACTICING, required=5, within_days=45, min_difficulty=2, distinct_days=3),
    SkillRule(SkillState.CAPABLE, required=5, within_days=60, min_difficulty=3, max_help=0,
              distinct_days=4, last_n_attempts=7),
    SkillRule(SkillState.PROVEN, required=0, within_days=3650, proofs=1),
    SkillRule(SkillState.MASTERED, required=0, within_days=3650, proofs=2, trials=1),
)


@dataclass(frozen=True)
class ProgressionConfig:
    # --- XP formula ------------------------------------------------------------
    # award = base[difficulty] × duration_factor × outcome × help × kind × anti-farming
    base_xp_by_difficulty: dict[int, int] = field(
        default_factory=lambda: {1: 20, 2: 40, 3: 70, 4: 110, 5: 160})
    # duration_factor = clamp(floor + slope × estimated_minutes / 60, floor, cap)
    # Uses the *estimate*, never actual time, so stretching a quest earns nothing.
    duration_floor: float = 0.75
    duration_slope: float = 0.25
    duration_cap: float = 1.25
    outcome_multiplier: dict[str, float] = field(
        default_factory=lambda: {"cleared": 1.0, "partial": 0.5, "not_cleared": 0.0})
    help_multiplier: dict[str, float] = field(
        default_factory=lambda: {"none": 1.0, "hint": 0.75, "solution": 0.5})
    kind_multiplier: dict[str, float] = field(default_factory=lambda: {
        QuestKind.MAIN.value: 1.2, QuestKind.DAILY.value: 1.0, QuestKind.SIDE.value: 0.8,
        QuestKind.CHALLENGE.value: 1.3, QuestKind.EXPLORATION.value: 1.0})
    honest_attempt_xp: int = 10          # recorded but not cleared (only if the quest was started)
    min_estimate_for_formula: int = 5    # quests estimated under this earn a flat tiny_quest_xp
    tiny_quest_xp: int = 5
    # Anti-farming
    same_skill_daily_decay: float = 0.5  # nth completion of a skill in a local day × 1/(1+decay×(n-1))
    below_level_multiplier: float = 0.5  # difficulty below the Player's verified level for the skill
    daily_soft_cap: int = 1500           # XP above this in a local day is multiplied by over_cap_multiplier
    over_cap_multiplier: float = 0.25
    # Bonuses (each awarded once, enforced by idempotency keys)
    daily_clear_bonus: int = 30
    milestone_bonus: int = 100
    goal_completion_bonus: int = 300
    skill_advance_bonus: int = 50
    # --- Levels ----------------------------------------------------------------
    # XP needed to go from level L to L+1 = round(level_base × L^level_exponent)
    level_base: int = 100
    level_exponent: float = 1.35
    attribute_level_base: int = 60
    max_level: int = 200
    # --- Skills, development, rank -----------------------------------------------
    skill_rules: tuple[SkillRule, ...] = DEFAULT_SKILL_RULES
    # Development (0..100) = mean of the top K verified states ÷ MASTERED × 100,
    # where K = number of catalogue skills in the attribute. Undiscovered skills
    # count as 0, so awakening or adding a skill never lowers the score.
    # Rank thresholds: (rank, trials needed, distinct attributes with a trial, proofs needed)
    rank_requirements: tuple[tuple[str, int, int, int], ...] = (
        ("D", 1, 1, 0), ("C", 3, 2, 1), ("B", 6, 3, 3), ("A", 10, 4, 5), ("S", 15, 5, 8))

    @classmethod
    def from_overrides(cls, overrides: dict[str, Any] | None) -> "ProgressionConfig":
        return _apply_overrides(cls(), overrides)


@dataclass(frozen=True)
class PlanningConfig:
    priority_weight: dict[str, float] = field(default_factory=lambda: {
        Priority.FOCUS.value: 1.0, Priority.GROW.value: 0.6, Priority.MAINTAIN.value: 0.3, Priority.DORMANT.value: 0.0})
    goal_priority_weight: dict[str, float] = field(default_factory=lambda: {
        "low": 0.25, "medium": 0.5, "high": 0.75, "critical": 1.0})
    # score = w_attr·attr + w_goal·goal + w_quest·quest_priority + w_deadline·urgency
    #       + w_neglect·neglect + w_value·north_star − w_resched·reschedules
    w_attr: float = 0.35
    w_goal: float = 0.2
    w_quest: float = 0.15
    w_deadline: float = 0.15
    w_neglect: float = 0.1
    w_value: float = 0.05
    w_resched: float = 0.1
    w_pinned: float = 0.5                    # the Player scheduled it for this day themselves: beats System suggestions
    same_attribute_decay: float = 0.7   # each extra pick from one attribute multiplies its score
    max_core: int = 3
    max_optional: int = 2
    max_per_skill: int = 2
    core_share_of_budget: float = 0.85  # optional quests may use the rest
    minimum_day_threshold: int = 30     # below this many focus minutes → Minimum Clear
    minimum_day_max_minutes: int = 20
    minimum_day_options: int = 3
    recovery_budget_cap: int = 45
    recovery_days: int = 3
    recovery_gap_days: int = 2          # this many days with no activity triggers recovery
    low_completion_threshold: float = 0.5
    low_completion_days: int = 3        # consecutive days below threshold trigger recovery
    capacity_factor_floor: float = 0.7  # recent completion < 60% shrinks the budget down to this
    reschedule_limit: int = 2           # after this, the System asks to redesign the quest
    deadline_horizon_days: int = 21     # urgency rises over this many days before a deadline
    neglect_days: dict[str, int] = field(default_factory=lambda: {
        Priority.GROW.value: 10, Priority.MAINTAIN.value: 14})
    # Protected categories that can never host quests, regardless of attribute.
    never_host: frozenset[BlockCategory] = frozenset({BlockCategory.SLEEP, BlockCategory.WORK, BlockCategory.LEISURE})
    transition_minutes: int = 5         # gap left between consecutive focus quests

    @classmethod
    def from_overrides(cls, overrides: dict[str, Any] | None) -> "PlanningConfig":
        return _apply_overrides(cls(), overrides)


def _apply_overrides(base: Any, overrides: dict[str, Any] | None) -> Any:
    if not overrides:
        return base
    allowed = {f.name for f in fields(base)}
    unknown = set(overrides) - allowed
    if unknown:
        raise ValueError(f"Unknown config keys: {sorted(unknown)}")
    merged: dict[str, Any] = {}
    for key, value in overrides.items():
        current = getattr(base, key)
        merged[key] = {**current, **value} if isinstance(current, dict) and isinstance(value, dict) else value
    return replace(base, **merged)
