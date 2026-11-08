from datetime import date, timedelta

import pytest

from app.domain.enums import (AttributeKey as A, Blocker, Feel, GoalStatus, HelpLevel, Priority, QuestOutcome)
from app.domain.errors import ValidationFailed
from app.domain.feedback import (Feedback, PastAttempt, adaptations, update_estimate_ratio, validate_feedback)
from app.domain.insights import AttributeSnapshot, GoalSnapshot, SkillHistory, generate_insights
from app.domain.progression import DayActivity
from app.domain.reflection import CompletedQuest, build_daily_summary

TODAY = date(2026, 11, 8)


def fb(**kw):
    base = dict(outcome=QuestOutcome.CLEARED, actual_minutes=50, feel=Feel.RIGHT, engagement=4)
    base.update(kw)
    return Feedback(**base)


# ---- feedback ------------------------------------------------------------------

def test_valid_feedback_passes():
    assert validate_feedback(fb()).actual_minutes == 50


@pytest.mark.parametrize("kw", [
    dict(actual_minutes=-1), dict(actual_minutes=721), dict(engagement=0), dict(engagement=6),
    dict(outcome=QuestOutcome.NOT_CLEARED), dict(outcome=QuestOutcome.PARTIAL),
    dict(blockers=(Blocker.LOW_ENERGY, Blocker.LOW_ENERGY)), dict(reflection="x" * 2001),
])
def test_malformed_feedback_rejected(kw):
    with pytest.raises(ValidationFailed):
        validate_feedback(fb(**kw))


def test_not_cleared_needs_a_blocker():
    assert validate_feedback(fb(outcome=QuestOutcome.NOT_CLEARED, blockers=(Blocker.INTERRUPTED,)))


def test_estimate_ratio_ewma_and_clamp():
    assert update_estimate_ratio(None, 90, 60) == 1.5
    assert update_estimate_ratio(1.0, 120, 60) == pytest.approx(1.3)
    assert update_estimate_ratio(None, 1000, 10) == 4.0
    assert update_estimate_ratio(None, 0, 30) == 1.0
    with pytest.raises(ValidationFailed):
        update_estimate_ratio(None, 10, 0)


def test_two_easy_clean_clears_raise_difficulty():
    prev = [PastAttempt(QuestOutcome.CLEARED, Feel.TOO_EASY, HelpLevel.NONE, 4)]
    out = adaptations(fb(feel=Feel.TOO_EASY, help=HelpLevel.NONE), skill_name="Graphs", difficulty=3,
                      estimated_minutes=60, previous_for_skill=prev)
    assert ("raise_difficulty", {"difficulty": 4}) in [(a.code, a.change) for a in out]
    once = adaptations(fb(feel=Feel.TOO_EASY), skill_name="Graphs", difficulty=3, estimated_minutes=60, previous_for_skill=[])
    assert "raise_difficulty" not in {a.code for a in once}


def test_repeated_struggle_lowers_difficulty_and_single_struggle_holds():
    prev = [PastAttempt(QuestOutcome.NOT_CLEARED, Feel.TOO_HARD, None, 3)]
    out = adaptations(fb(outcome=QuestOutcome.NOT_CLEARED, feel=Feel.TOO_HARD, blockers=(Blocker.MISSING_PREREQUISITE,)),
                      skill_name="DP", difficulty=3, estimated_minutes=45, previous_for_skill=prev)
    codes = [a.code for a in out]
    assert "lower_difficulty" in codes and "add_prerequisite" not in codes
    single = adaptations(fb(feel=Feel.TOO_HARD), skill_name="DP", difficulty=3, estimated_minutes=45, previous_for_skill=[])
    assert [a.code for a in single] == ["hold_difficulty"]


def test_estimate_and_capacity_adaptations():
    out = adaptations(fb(actual_minutes=90, blockers=(Blocker.LOW_ENERGY,), outcome=QuestOutcome.PARTIAL),
                      skill_name="Reading", difficulty=2, estimated_minutes=60, previous_for_skill=[])
    codes = {a.code: a for a in out}
    assert codes["estimate_up"].change == {"estimate_hint": 90}
    assert codes["lighter_tomorrow"].change["capacity_delta_minutes"] == -15
    fast = adaptations(fb(actual_minutes=20), skill_name="Reading", difficulty=2, estimated_minutes=60, previous_for_skill=[])
    assert fast[0].code == "estimate_down"


def test_low_engagement_twice_changes_format():
    prev = [PastAttempt(QuestOutcome.CLEARED, Feel.RIGHT, None, 2)]
    out = adaptations(fb(engagement=1), skill_name="Reading", difficulty=2, estimated_minutes=50, previous_for_skill=prev)
    assert "change_format" in {a.code for a in out}


# ---- insights --------------------------------------------------------------------

def test_neglect_respects_priority():
    attrs = [AttributeSnapshot(A.CONNECTION, Priority.MAINTAIN, TODAY - timedelta(days=19)),
             AttributeSnapshot(A.CONTRIBUTION, Priority.DORMANT, TODAY - timedelta(days=60)),
             AttributeSnapshot(A.WEALTH, Priority.FOCUS, None),
             AttributeSnapshot(A.WISDOM, Priority.GROW, TODAY - timedelta(days=3))]
    found = generate_insights(TODAY, attrs, [], [], [], {}, 110)
    neglect = [i for i in found if i.code == "neglected_attribute"]
    assert [i.attribute for i in neglect] == [A.CONNECTION]
    assert "19 days" in neglect[0].explanation and "Dormant" in neglect[0].recommendation


def test_positive_and_skill_insights():
    attrs = [AttributeSnapshot(A.HEALTH, Priority.GROW, TODAY, (0, 2, 3, 1))]
    skills = [SkillHistory("s1", "DP", A.WEALTH, ((TODAY, QuestOutcome.NOT_CLEARED, Feel.TOO_HARD),
                                                  (TODAY, QuestOutcome.CLEARED, Feel.TOO_HARD),
                                                  (TODAY, QuestOutcome.CLEARED, Feel.RIGHT)), 1.5, 4),
              SkillHistory("s2", "Graphs", A.WEALTH, (), 0.6, 3, rule_fraction=0.8, next_state_name="Capable")]
    codes = [i.code for i in generate_insights(TODAY, attrs, skills, [], [], {}, 110)]
    assert codes.count("unrealistic_estimates") == 2
    assert {"consistent_progress", "repeated_difficulty", "near_advance"} <= set(codes)


def test_goal_and_capacity_insights():
    goals = [GoalSnapshot("g1", "Run 5K", A.HEALTH, GoalStatus.ACTIVE, TODAY - timedelta(days=30), None, 1, 3),
             GoalSnapshot("g2", "Tax filing", A.WEALTH, GoalStatus.ACTIVE, TODAY, TODAY + timedelta(days=7), 0, 4),
             GoalSnapshot("g3", "Parked", A.CONTRIBUTION, GoalStatus.DORMANT, None, None, 0, 1)]
    planned = {TODAY - timedelta(days=d): 150 for d in (1, 2, 3)}
    days = [DayActivity(TODAY - timedelta(days=d), 1, 1, 1) for d in range(1, 7)]
    codes = [(i.code, i.ref) for i in generate_insights(TODAY, [], [], goals, days, planned, 110)]
    assert ("unfinished_goal", "g1") in codes and ("deadline_risk", "g2") in codes
    assert all(ref != "g3" for _, ref in codes)
    assert ("over_capacity", None) in codes and ("consistent_days", None) in codes


# ---- reflection --------------------------------------------------------------------

def test_daily_summary_headline_and_recommendations():
    done = [CompletedQuest("Graph Gate", A.WEALTH, QuestOutcome.CLEARED, 70, "Union-find for cycles"),
            CompletedQuest("Tempo", A.HEALTH, QuestOutcome.CLEARED, 40),
            CompletedQuest("DP", A.WEALTH, QuestOutcome.NOT_CLEARED, 10)]
    s = build_daily_summary(TODAY, done, 3, [Blocker.LOW_ENERGY], [], [])
    assert s.headline == "You moved Wealth and Health forward today."
    assert s.xp_total == 120 and s.challenges == ("energy was low",) and s.learnings == ("Union-find for cycles",)
    empty = build_daily_summary(TODAY, [], 0, [], [], [])
    assert "Nothing is owed" in empty.headline


def test_neglect_counts_from_start_not_from_never():
    """A brand-new Player is not told every attribute has 'gone quiet' on day one."""
    fresh = [AttributeSnapshot(A.HEALTH, Priority.GROW, None, (), TODAY)]
    assert not [i for i in generate_insights(TODAY, fresh, [], [], [], {}, 110) if i.code == "neglected_attribute"]
    old = [AttributeSnapshot(A.HEALTH, Priority.GROW, None, (), TODAY - timedelta(days=30))]
    found = [i for i in generate_insights(TODAY, old, [], [], [], {}, 110) if i.code == "neglected_attribute"]
    assert found and "30 days since you started" in found[0].explanation
