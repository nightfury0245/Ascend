"""Quest and goal lifecycle state machines.

Pure functions: each takes the current state and returns a new state plus an
event name. Persistence and authorisation happen in the service layer; these
functions only decide whether a transition is legal and what it changes.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime, timezone

from .enums import GoalStatus, QuestOutcome, QuestStatus
from .errors import InvalidTransition, ValidationFailed

TERMINAL_QUEST_STATES = frozenset({QuestStatus.DONE, QuestStatus.CANCELLED})


def _require_aware(ts: datetime) -> datetime:
    if ts.tzinfo is None:
        raise ValidationFailed("Timestamps must be timezone-aware (UTC).")
    return ts.astimezone(timezone.utc)


@dataclass(frozen=True)
class QuestState:
    status: QuestStatus = QuestStatus.PLANNED
    scheduled_date: date | None = None
    original_date: date | None = None
    reschedule_count: int = 0
    started_at: datetime | None = None
    resumed_at: datetime | None = None   # start of the current active stretch
    active_seconds: int = 0
    completed_at: datetime | None = None
    outcome: QuestOutcome | None = None
    skip_reason: str | None = None
    cancel_reason: str | None = None
    version: int = 0                      # optimistic-concurrency counter, bumped on every transition


@dataclass(frozen=True)
class Transition:
    state: QuestState
    event: str


_ALLOWED: dict[str, frozenset[QuestStatus]] = {
    "start": frozenset({QuestStatus.PLANNED, QuestStatus.PAUSED}),
    "pause": frozenset({QuestStatus.IN_PROGRESS}),
    "complete": frozenset({QuestStatus.PLANNED, QuestStatus.IN_PROGRESS, QuestStatus.PAUSED}),
    "skip": frozenset({QuestStatus.PLANNED, QuestStatus.PAUSED}),
    "reschedule": frozenset({QuestStatus.PLANNED, QuestStatus.PAUSED, QuestStatus.SKIPPED, QuestStatus.EXPIRED}),
    "cancel": frozenset({QuestStatus.PLANNED, QuestStatus.IN_PROGRESS, QuestStatus.PAUSED,
                         QuestStatus.SKIPPED, QuestStatus.EXPIRED}),
    "expire": frozenset({QuestStatus.PLANNED}),
}


def _check(action: str, state: QuestState) -> None:
    if state.status not in _ALLOWED[action]:
        raise InvalidTransition(
            f"Can't {action} a quest that is {state.status.value.replace('_', ' ')}.",
            action=action, status=state.status.value)


def _bank_active_time(state: QuestState, now: datetime) -> int:
    if state.status == QuestStatus.IN_PROGRESS and state.resumed_at is not None:
        return state.active_seconds + max(0, int((now - state.resumed_at).total_seconds()))
    return state.active_seconds


def start(state: QuestState, now: datetime) -> Transition:
    now = _require_aware(now)
    _check("start", state)
    event = "resumed" if state.status == QuestStatus.PAUSED else "started"
    return Transition(replace(state, status=QuestStatus.IN_PROGRESS, started_at=state.started_at or now,
                              resumed_at=now, version=state.version + 1), event)


def pause(state: QuestState, now: datetime) -> Transition:
    now = _require_aware(now)
    _check("pause", state)
    return Transition(replace(state, status=QuestStatus.PAUSED, active_seconds=_bank_active_time(state, now),
                              resumed_at=None, version=state.version + 1), "paused")


def complete(state: QuestState, now: datetime, outcome: QuestOutcome) -> Transition:
    now = _require_aware(now)
    _check("complete", state)
    return Transition(replace(state, status=QuestStatus.DONE, outcome=outcome, completed_at=now,
                              active_seconds=_bank_active_time(state, now), resumed_at=None,
                              version=state.version + 1), "completed")


def skip(state: QuestState, reason: str) -> Transition:
    _check("skip", state)
    if not reason or not reason.strip():
        raise ValidationFailed("Say why you're skipping it. The planner uses the reason.")
    return Transition(replace(state, status=QuestStatus.SKIPPED, skip_reason=reason.strip()[:200],
                              resumed_at=None, version=state.version + 1), "skipped")


def reschedule(state: QuestState, new_date: date, today: date, limit: int, confirm_beyond_limit: bool = False) -> Transition:
    _check("reschedule", state)
    if new_date < today:
        raise ValidationFailed("A quest can't be rescheduled into the past.", new_date=new_date.isoformat())
    if state.reschedule_count >= limit and not confirm_beyond_limit:
        raise InvalidTransition(
            f"This quest has been moved {state.reschedule_count} times. Redesign it or confirm moving it again.",
            action="reschedule", reschedule_count=state.reschedule_count, limit=limit)
    return Transition(replace(state, status=QuestStatus.PLANNED, scheduled_date=new_date,
                              original_date=state.original_date or state.scheduled_date,
                              reschedule_count=state.reschedule_count + 1, skip_reason=None,
                              resumed_at=None, version=state.version + 1), "rescheduled")


def cancel(state: QuestState, reason: str | None = None) -> Transition:
    _check("cancel", state)
    return Transition(replace(state, status=QuestStatus.CANCELLED, cancel_reason=(reason or "").strip()[:200] or None,
                              resumed_at=None, version=state.version + 1), "cancelled")


def expire(state: QuestState) -> Transition:
    """Day rollover: unstarted quests from past days are released, never stacked."""
    _check("expire", state)
    return Transition(replace(state, status=QuestStatus.EXPIRED, version=state.version + 1), "expired")


def elapsed_seconds(state: QuestState, now: datetime) -> int:
    return _bank_active_time(state, _require_aware(now))


# --- Goals ------------------------------------------------------------------------

_GOAL_ALLOWED: dict[GoalStatus, frozenset[GoalStatus]] = {
    GoalStatus.DRAFT: frozenset({GoalStatus.ACTIVE, GoalStatus.DORMANT, GoalStatus.ABANDONED}),
    GoalStatus.ACTIVE: frozenset({GoalStatus.DORMANT, GoalStatus.COMPLETED, GoalStatus.ABANDONED}),
    GoalStatus.DORMANT: frozenset({GoalStatus.ACTIVE, GoalStatus.ABANDONED}),
    GoalStatus.COMPLETED: frozenset({GoalStatus.ARCHIVED, GoalStatus.ACTIVE}),
    GoalStatus.ABANDONED: frozenset({GoalStatus.ARCHIVED, GoalStatus.ACTIVE}),
    GoalStatus.ARCHIVED: frozenset(),
}


def change_goal_status(current: GoalStatus, target: GoalStatus) -> GoalStatus:
    if target == current:
        return current
    if target not in _GOAL_ALLOWED[current]:
        raise InvalidTransition(f"A {current.value} goal can't become {target.value}.",
                                current=current.value, target=target.value)
    return target


@dataclass(frozen=True)
class MilestoneProgress:
    done: int
    total: int

    @property
    def fraction(self) -> float:
        return self.done / self.total if self.total else 0.0


def goal_progress(milestones_done: list[bool]) -> MilestoneProgress:
    return MilestoneProgress(sum(1 for m in milestones_done if m), len(milestones_done))
