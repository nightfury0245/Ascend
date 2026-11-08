from datetime import date, datetime, timedelta, timezone

import pytest

from app.domain import lifecycle as lc
from app.domain.enums import GoalStatus, QuestOutcome, QuestStatus
from app.domain.errors import InvalidTransition, ValidationFailed

T0 = datetime(2026, 11, 8, 14, 0, tzinfo=timezone.utc)


def planned(day=date(2026, 11, 8)):
    return lc.QuestState(scheduled_date=day)


def test_start_pause_resume_complete_tracks_active_time():
    s = lc.start(planned(), T0).state
    assert s.status == QuestStatus.IN_PROGRESS and s.started_at == T0
    s = lc.pause(s, T0 + timedelta(minutes=20)).state
    assert s.status == QuestStatus.PAUSED and s.active_seconds == 1200
    t = lc.start(s, T0 + timedelta(minutes=50))
    assert t.event == "resumed" and t.state.started_at == T0
    done = lc.complete(t.state, T0 + timedelta(minutes=60), QuestOutcome.CLEARED).state
    assert done.status == QuestStatus.DONE and done.active_seconds == 1800 and done.outcome == QuestOutcome.CLEARED
    assert done.version == 4


@pytest.mark.parametrize("action", ["start", "pause", "skip", "cancel", "complete"])
def test_terminal_states_reject_every_transition(action):
    done = lc.complete(planned(), T0, QuestOutcome.CLEARED).state
    with pytest.raises(InvalidTransition):
        if action == "start":
            lc.start(done, T0)
        elif action == "pause":
            lc.pause(done, T0)
        elif action == "skip":
            lc.skip(done, "x")
        elif action == "cancel":
            lc.cancel(done)
        else:
            lc.complete(done, T0, QuestOutcome.CLEARED)


def test_duplicate_completion_is_rejected():
    done = lc.complete(lc.start(planned(), T0).state, T0, QuestOutcome.CLEARED).state
    with pytest.raises(InvalidTransition):
        lc.complete(done, T0, QuestOutcome.CLEARED)


def test_pause_requires_in_progress():
    with pytest.raises(InvalidTransition):
        lc.pause(planned(), T0)


def test_skip_requires_reason_and_reschedule_restores_planned():
    with pytest.raises(ValidationFailed):
        lc.skip(planned(), "  ")
    s = lc.skip(planned(), "No time").state
    assert s.status == QuestStatus.SKIPPED and s.skip_reason == "No time"
    r = lc.reschedule(s, date(2026, 11, 9), date(2026, 11, 8), limit=2).state
    assert r.status == QuestStatus.PLANNED and r.original_date == date(2026, 11, 8)
    assert r.reschedule_count == 1 and r.skip_reason is None


def test_reschedule_limit_and_past_dates():
    s = planned()
    today = date(2026, 11, 8)
    s = lc.reschedule(s, date(2026, 11, 9), today, 2).state
    s = lc.reschedule(s, date(2026, 11, 10), today, 2).state
    with pytest.raises(InvalidTransition):
        lc.reschedule(s, date(2026, 11, 11), today, 2)
    s = lc.reschedule(s, date(2026, 11, 11), today, 2, confirm_beyond_limit=True).state
    assert s.reschedule_count == 3 and s.original_date == date(2026, 11, 8)
    with pytest.raises(ValidationFailed):
        lc.reschedule(s, date(2026, 11, 1), today, 5)


def test_expire_only_unstarted_and_cancel_from_in_progress():
    assert lc.expire(planned()).state.status == QuestStatus.EXPIRED
    running = lc.start(planned(), T0).state
    with pytest.raises(InvalidTransition):
        lc.expire(running)
    c = lc.cancel(running, "Not relevant any more").state
    assert c.status == QuestStatus.CANCELLED and c.cancel_reason == "Not relevant any more"


def test_naive_timestamps_rejected():
    with pytest.raises(ValidationFailed):
        lc.start(planned(), datetime(2026, 11, 8, 14, 0))


def test_elapsed_seconds_while_running():
    s = lc.start(planned(), T0).state
    assert lc.elapsed_seconds(s, T0 + timedelta(minutes=7)) == 420


def test_goal_status_machine():
    assert lc.change_goal_status(GoalStatus.DRAFT, GoalStatus.ACTIVE) == GoalStatus.ACTIVE
    assert lc.change_goal_status(GoalStatus.ACTIVE, GoalStatus.DORMANT) == GoalStatus.DORMANT
    assert lc.change_goal_status(GoalStatus.COMPLETED, GoalStatus.ARCHIVED) == GoalStatus.ARCHIVED
    with pytest.raises(InvalidTransition):
        lc.change_goal_status(GoalStatus.DORMANT, GoalStatus.COMPLETED)
    with pytest.raises(InvalidTransition):
        lc.change_goal_status(GoalStatus.ARCHIVED, GoalStatus.ACTIVE)
    p = lc.goal_progress([True, False, True, False])
    assert (p.done, p.total, p.fraction) == (2, 4, 0.5)
    assert lc.goal_progress([]).fraction == 0.0
