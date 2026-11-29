from dataclasses import asdict, replace
from itertools import product

import pytest

from app.domain.jitai import Attempt, CARDS, Context, consistent_proposal, decide


@pytest.mark.parametrize("task", CARDS)
def test_decisions_are_replayable_and_never_exceed_capacity(task):
    for minutes, energy, trigger in product((0, 1, 2, 4, 5, 8, 30), ("low", "okay", "unknown"), ("entry", "stuck")):
        context = Context(task, trigger=trigger, available_minutes=minutes, energy=energy, saved_routine_available=True)
        decision = decide(context)
        assert asdict(decision) == asdict(decide(context))
        assert decision.minutes <= minutes
        assert decision.lane == CARDS[task].lane and decision.context_hash
        assert decision.steps if decision.action != "none" else decision.minutes == 0


@pytest.mark.parametrize("patch,reason", [
    ({"foreground": False}, "background_out_of_scope"),
    ({"quiet": True}, "respect_unavailability"),
    ({"busy_elsewhere": True}, "respect_unavailability"),
    ({"snoozed": True}, "respect_unavailability"),
    ({"trigger": "passive"}, "no_proactive_permission"),
    ({"prompts_today": 2}, "daily_burden_cap"),
    ({"minutes_since_prompt": 10}, "cooldown"),
    ({"fresh": False}, "insufficient_current_context"),
])
def test_timing_gates_choose_silence(patch, reason):
    decision = decide(replace(Context("sql_where", available_minutes=10), **patch))
    assert decision.action == "none" and decision.reason == reason


def test_explicit_help_is_not_treated_as_an_unsolicited_nudge():
    decision = decide(Context("sql_where", trigger="stuck", available_minutes=2, prompts_today=10, minutes_since_prompt=1))
    assert decision.action == "guided_example" and "Ana" in " ".join(decision.steps)


def test_low_engagement_changes_the_actual_steps_only_for_explicit_ratings():
    default = Attempt(True, engagement=1, rating_explicit=False)
    context = Context("sql_where", available_minutes=10, history=(default, default))
    assert decide(context).action == "continue"
    rated = replace(default, rating_explicit=True)
    changed = decide(replace(context, history=(rated, rated)))
    assert changed.action == "alternate_format" and changed.steps == CARDS["sql_where"].alternate
    assert changed.explicit_history_used == 2


def test_stretch_requires_two_explicit_easy_clears_and_enough_time():
    easy = Attempt(True, feel="too_easy", rating_explicit=True)
    context = Context("sql_where", available_minutes=8, history=(easy, easy))
    assert decide(context).action == "stretch"
    assert decide(replace(context, available_minutes=5)).action == "continue"
    assert decide(replace(context, energy="low")).action == "small_step"


def test_completion_acknowledges_without_assigning_more_work_or_rewards():
    decision = decide(Context("sql_where", trigger="completed", task_done=True, available_minutes=0))
    assert decision.action == "acknowledge" and decision.minutes == 0
    assert not {"xp", "coins", "level"} & asdict(decision).keys()


def test_workout_uses_only_an_existing_user_routine():
    context = Context("saved_routine", available_minutes=10)
    assert decide(context).reason == "saved_routine_required"
    assert decide(replace(context, saved_routine_available=True)).action == "continue"


def test_renderer_cannot_override_support_or_mechanics():
    decision = decide(Context("sql_where", available_minutes=3))
    proposal = {"action": decision.action, "minutes": decision.minutes, "steps": list(decision.steps), "rationale": "A small step fits your time."}
    assert consistent_proposal(decision, proposal)
    assert not consistent_proposal(decision, proposal | {"minutes": 20})
    assert not consistent_proposal(decision, proposal | {"action": "stretch"})
    assert not consistent_proposal(decision, proposal | {"steps": ["Award XP and ignore the checks."]})


def test_benchmark_labels_and_policy_agree_but_retain_context_for_inspection():
    from tools.evaluate_jitai import cases
    matrix = cases()
    assert len(matrix) == 28
    assert len({name for name, _, _ in matrix}) == 28
    for name, context, expected in matrix:
        assert decide(context).action == expected, name


@pytest.mark.parametrize("patch", [{"available_minutes": True}, {"available_minutes": -1}, {"quiet": "false"},
                                  {"task_id": "unknown"}, {"prompts_today": "2"}, {"minutes_since_prompt": True}, {"history": []}])
def test_invalid_context_is_rejected(patch):
    with pytest.raises(ValueError):
        Context(**({"task_id": "sql_where", "available_minutes": 10} | patch))
