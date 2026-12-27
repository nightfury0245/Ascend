"""Post-quest feedback: validation and deterministic adaptation signals.

Feedback is persisted as-is; the signals derived here feed the planner (learned
estimate ratios, difficulty steps, a lighter next day) and are written to the
System Log with their reasons.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .enums import Blocker, Feel, HelpLevel, QuestOutcome
from .errors import ValidationFailed

MAX_TEXT = 2000
MAX_MINUTES = 12 * 60


@dataclass(frozen=True)
class Feedback:
    outcome: QuestOutcome
    actual_minutes: int
    feel: Feel
    engagement: int                          # 1 (dull) .. 5 (absorbing)
    blockers: tuple[Blocker, ...] = ()
    help: HelpLevel | None = None
    learning: str | None = None              # what you learned or achieved
    reflection: str | None = None            # optional free text


def validate_feedback(fb: Feedback) -> Feedback:
    if not 0 <= fb.actual_minutes <= MAX_MINUTES:
        raise ValidationFailed("Actual minutes must be between 0 and 720.", actual_minutes=fb.actual_minutes)
    if not 1 <= fb.engagement <= 5:
        raise ValidationFailed("Engagement must be between 1 and 5.", engagement=fb.engagement)
    if fb.outcome == QuestOutcome.NOT_CLEARED and not fb.blockers:
        raise ValidationFailed("Pick what got in the way. The planner uses it to adjust tomorrow.")
    if len(set(fb.blockers)) != len(fb.blockers):
        raise ValidationFailed("Each blocker can be listed once.")
    for name in ("learning", "reflection"):
        text = getattr(fb, name)
        if text is not None and len(text) > MAX_TEXT:
            raise ValidationFailed(f"{name.capitalize()} is limited to {MAX_TEXT} characters.")
    return fb


def update_estimate_ratio(previous: float | None, actual_minutes: int, estimated_minutes: int,
                          alpha: float = 0.3) -> float:
    """Exponentially weighted actual/estimate ratio for a skill, clamped to 0.25–4."""
    if estimated_minutes <= 0:
        raise ValidationFailed("Estimated minutes must be positive.")
    observed = max(0.25, min(4.0, actual_minutes / estimated_minutes)) if actual_minutes > 0 else 1.0
    if previous is None:
        return round(observed, 3)
    return round(alpha * observed + (1 - alpha) * previous, 3)


@dataclass(frozen=True)
class PastAttempt:
    outcome: QuestOutcome
    feel: Feel
    help: HelpLevel | None
    engagement: int


@dataclass(frozen=True)
class Adaptation:
    code: str
    message: str
    change: dict = field(default_factory=dict)


def adaptations(fb: Feedback, *, skill_name: str, difficulty: int, estimated_minutes: int,
                previous_for_skill: list[PastAttempt]) -> list[Adaptation]:
    """What the System will change, based on this feedback and the last attempt at the same skill."""
    out: list[Adaptation] = []
    last = previous_for_skill[-1] if previous_for_skill else None
    clean = fb.outcome == QuestOutcome.CLEARED and fb.help in (None, HelpLevel.NONE)

    if fb.feel == Feel.TOO_EASY and clean and last and last.feel == Feel.TOO_EASY and last.outcome == QuestOutcome.CLEARED:
        if difficulty < 5:
            out.append(Adaptation("raise_difficulty", f"Your {skill_name} difficulty target moves up one step. Support can offer a quality check on the next quest.",
                                  {"difficulty": difficulty + 1}))
    struggling_now = fb.feel == Feel.TOO_HARD or fb.outcome == QuestOutcome.NOT_CLEARED
    struggling_before = last is not None and (last.feel == Feel.TOO_HARD or last.outcome == QuestOutcome.NOT_CLEARED)
    if struggling_now and struggling_before:
        out.append(Adaptation("lower_difficulty",
                              f"Your {skill_name} difficulty target drops one step. Open ‘I'm stuck’ for a review of the next quest.",
                              {"difficulty": max(1, difficulty - 1), "add_review": True}))
    elif struggling_now:
        out.append(Adaptation("hold_difficulty", f"{skill_name} difficulty is held for the next attempt.", {}))

    if fb.actual_minutes > estimated_minutes * 1.25:
        new = int(round(fb.actual_minutes / 5.0) * 5)
        out.append(Adaptation("estimate_up", f"Estimates for {skill_name} quests move toward {new} minutes.",
                              {"estimate_hint": new}))
    elif 0 < fb.actual_minutes < estimated_minutes * 0.7:
        new = max(5, int(round(fb.actual_minutes / 5.0) * 5))
        out.append(Adaptation("estimate_down", f"Estimates for {skill_name} quests move toward {new} minutes.",
                              {"estimate_hint": new}))

    if Blocker.LOW_ENERGY in fb.blockers or Blocker.NOT_ENOUGH_TIME in fb.blockers:
        out.append(Adaptation("lighter_tomorrow", "Tomorrow starts 15 minutes lighter. Nothing carries over.",
                              {"capacity_delta_minutes": -15, "days": 1}))
    if Blocker.MISSING_PREREQUISITE in fb.blockers and not any(a.code == "lower_difficulty" for a in out):
        out.append(Adaptation("add_prerequisite", f"Use ‘I'm stuck’ to check {skill_name} prerequisites before the next attempt.",
                              {"add_review": True}))
    if fb.engagement <= 2 and last is not None and last.engagement <= 2:
        out.append(Adaptation("change_format", f"A checklist format is available in the next {skill_name} quest's support.",
                              {"vary_format": True}))
    return out
