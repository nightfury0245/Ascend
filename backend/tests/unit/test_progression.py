from datetime import date, datetime, timedelta, timezone

import pytest

from app.domain import progression as pg
from app.domain.config import ProgressionConfig
from app.domain.enums import (AttributeKey, EvidenceKind, HelpLevel, QuestKind, QuestOutcome, Rank, SkillState)
from app.domain.errors import DuplicateAward, ValidationFailed

CFG = ProgressionConfig()
NOW = datetime(2026, 11, 8, 18, 0, tzinfo=timezone.utc)


def award(**kw):
    base = dict(quest_id="q1", kind=QuestKind.DAILY, difficulty=3, estimated_minutes=60,
                outcome=QuestOutcome.CLEARED, was_started=True)
    base.update(kw)
    return pg.quest_xp(pg.QuestAwardInput(**base), CFG)


# ---- levels -----------------------------------------------------------------

def test_level_curve_is_monotonic_and_exact_at_boundaries():
    first = pg.xp_to_next_level(1, 100, 1.35)
    assert first == 100
    assert pg.level_from_xp(0, 100, 1.35).level == 1
    assert pg.level_from_xp(first - 1, 100, 1.35).level == 1
    info = pg.level_from_xp(first, 100, 1.35)
    assert info.level == 2 and info.xp_into_level == 0
    needs = [pg.xp_to_next_level(l, 100, 1.35) for l in range(1, 30)]
    assert needs == sorted(needs)
    with pytest.raises(ValidationFailed):
        pg.level_from_xp(-1, 100, 1.35)


def test_level_cap():
    info = pg.level_from_xp(10**9, 100, 1.35, max_level=50)
    assert info.level == 50 and info.xp_for_next == 0


# ---- XP formula -------------------------------------------------------------

def test_base_award_uses_estimate_not_actual_time():
    a = award()
    assert a.amount == 70  # difficulty 3 base 70 × duration 1.0 at 60 min
    assert a.idempotency_key == "quest:q1:completion"
    longer = award(estimated_minutes=600)
    assert longer.amount == round(70 * CFG.duration_cap)


def test_help_partial_and_kind_multipliers():
    assert award(help=HelpLevel.HINT).amount == round(70 * 0.75)
    assert award(help=HelpLevel.SOLUTION).amount == 35
    assert award(outcome=QuestOutcome.PARTIAL).amount == 35
    assert award(kind=QuestKind.CHALLENGE).amount == round(70 * 1.3)
    assert award(kind=QuestKind.SIDE).amount == 56


def test_not_cleared_earns_honest_attempt_only_if_started():
    assert award(outcome=QuestOutcome.NOT_CLEARED).amount == CFG.honest_attempt_xp
    assert award(outcome=QuestOutcome.NOT_CLEARED, was_started=False).amount == 0


def test_tiny_quests_cannot_farm_xp():
    assert award(estimated_minutes=2, difficulty=5).amount == CFG.tiny_quest_xp


def test_below_level_quests_earn_less():
    normal = award(difficulty=2).amount
    below = award(difficulty=2, skill_verified_state=SkillState.CAPABLE).amount
    assert below == round(normal * CFG.below_level_multiplier)
    assert award(difficulty=3, skill_verified_state=SkillState.CAPABLE).amount == 70


def test_repeating_a_skill_the_same_day_decays():
    amounts = [award(same_skill_completions_today=n).amount for n in range(4)]
    assert amounts == sorted(amounts, reverse=True)
    assert amounts[1] == round(70 / 1.5)


def test_daily_soft_cap():
    assert award(xp_earned_today=CFG.daily_soft_cap).amount == round(70 * CFG.over_cap_multiplier)
    assert award(xp_earned_today=CFG.daily_soft_cap - 30).amount == 30 + round(40 * CFG.over_cap_multiplier)


def test_invalid_inputs_rejected():
    with pytest.raises(ValidationFailed):
        award(difficulty=6)
    with pytest.raises(ValidationFailed):
        award(estimated_minutes=0)


def test_breakdown_explains_every_multiplier():
    a = award(help=HelpLevel.HINT, same_skill_completions_today=1)
    labels = [l for l, _ in a.lines]
    assert "Used a hint" in labels and any(l.startswith("Same skill again") for l in labels)
    assert a.lines[-1] == ("Total", f"+{a.amount} XP")


def test_ledger_rejects_duplicate_awards_and_totals_by_attribute():
    ledger = pg.Ledger()
    e = pg.LedgerEntry("quest:q1:completion", 70, AttributeKey.WEALTH, NOW, "Graph Gate")
    ledger.record(e)
    with pytest.raises(DuplicateAward):
        ledger.record(e)
    ledger.record(pg.LedgerEntry("daily_clear:2026-11-08", 30, None, NOW, "Daily clear"))
    assert ledger.total() == 100 and ledger.total(AttributeKey.WEALTH) == 70
    assert ledger.earned_on(NOW - timedelta(hours=1), NOW + timedelta(hours=1)) == 100
    with pytest.raises(ValidationFailed):
        ledger.record(pg.LedgerEntry("x", -5, None, NOW, "bad"))


def test_bonus_keys_are_stable_for_idempotency():
    assert pg.bonus_award("daily_clear", "2026-11-08", CFG).idempotency_key == "daily_clear:2026-11-08"
    with pytest.raises(ValidationFailed):
        pg.bonus_award("free_xp", "x", CFG)


# ---- skills -----------------------------------------------------------------

def ev(i, days_ago, outcome=QuestOutcome.CLEARED, difficulty=3, help=HelpLevel.NONE, kind=EvidenceKind.QUEST, verified=True):
    at = NOW - timedelta(days=days_ago)
    return pg.Evidence(f"e{i}", "s", kind, at, at.date(), outcome, difficulty, help, verified)


def test_first_evidence_makes_skill_aware_then_learning():
    r = pg.evaluate_skill_state(SkillState.UNDISCOVERED, [ev(1, 0)], NOW, CFG)
    assert r.state == SkillState.AWARE and r.advanced
    r = pg.evaluate_skill_state(SkillState.UNDISCOVERED, [ev(1, 0), ev(2, 1)], NOW, CFG)
    assert r.state == SkillState.LEARNING
    assert r.next_rule.target == SkillState.PRACTICING


def test_capable_requires_independence_on_distinct_days():
    evs = [ev(i, i) for i in range(5)]  # 5 independent, 5 different days, difficulty 3
    assert pg.evaluate_skill_state(SkillState.PRACTICING, evs, NOW, CFG).state == SkillState.CAPABLE
    hinted = [ev(i, i, help=HelpLevel.HINT) for i in range(5)]
    r = pg.evaluate_skill_state(SkillState.PRACTICING, hinted, NOW, CFG)
    assert r.state == SkillState.PRACTICING and r.next_rule.have == 0


def test_farming_in_one_day_does_not_advance():
    same_day = [ev(i, 0) for i in range(10)]
    r = pg.evaluate_skill_state(SkillState.PRACTICING, same_day, NOW, CFG)
    assert r.state == SkillState.PRACTICING


def test_last_n_attempts_window_counts_recent_failures():
    evs = [ev(i, i + 3) for i in range(5)] + [ev(10 + i, i, outcome=QuestOutcome.NOT_CLEARED) for i in range(3)]
    r = pg.evaluate_skill_state(SkillState.PRACTICING, evs, NOW, CFG)
    assert r.state == SkillState.PRACTICING and r.next_rule.have == 4  # only 4 of last 7 qualify


def test_easy_evidence_does_not_count_for_capable():
    evs = [ev(i, i, difficulty=2) for i in range(7)]
    assert pg.evaluate_skill_state(SkillState.PRACTICING, evs, NOW, CFG).state == SkillState.PRACTICING


def test_proven_needs_a_real_proof_and_states_never_decay():
    evs = [ev(i, i) for i in range(5)]
    assert pg.evaluate_skill_state(SkillState.CAPABLE, evs, NOW, CFG).state == SkillState.CAPABLE
    proof = ev(99, 0, kind=EvidenceKind.PROOF)
    assert pg.evaluate_skill_state(SkillState.CAPABLE, evs + [proof], NOW, CFG).state == SkillState.PROVEN
    assert pg.evaluate_skill_state(SkillState.CAPABLE, [], NOW, CFG).state == SkillState.CAPABLE


def test_unverified_evidence_is_ignored():
    r = pg.evaluate_skill_state(SkillState.UNDISCOVERED, [ev(1, 0, verified=False)], NOW, CFG)
    assert r.state == SkillState.UNDISCOVERED


def test_skill_evaluation_requires_aware_now():
    with pytest.raises(ValidationFailed):
        pg.evaluate_skill_state(SkillState.AWARE, [], datetime(2026, 1, 1), CFG)


def test_development_score_never_drops_when_skills_are_added():
    base = pg.development_score([SkillState.CAPABLE, SkillState.PRACTICING], catalogue_size=6)
    awakened = pg.development_score([SkillState.CAPABLE, SkillState.PRACTICING, SkillState.UNDISCOVERED], 6)
    custom = pg.development_score([SkillState.CAPABLE, SkillState.PRACTICING] + [SkillState.AWARE] * 6, 6)
    assert base == awakened <= custom
    assert pg.development_score([SkillState.MASTERED] * 6, 6) == 100
    assert pg.development_score([], 6) == 0


# ---- rank & achievements ------------------------------------------------------

def test_rank_requires_trials_across_attributes_and_proofs():
    assert pg.compute_rank({}, 0, CFG).rank == Rank.E
    assert pg.compute_rank({AttributeKey.WEALTH: 1}, 0, CFG).rank == Rank.D
    r = pg.compute_rank({AttributeKey.WEALTH: 3}, 1, CFG)
    assert r.rank == Rank.D and r.next_rank == Rank.C   # 3 trials but only one attribute
    assert pg.compute_rank({AttributeKey.WEALTH: 2, AttributeKey.HEALTH: 1}, 1, CFG).rank == Rank.C
    assert dict((l, (h, n)) for l, h, n in r.requirements)["Attributes with a cleared trial"] == (1, 2)


def test_achievements_unlock_once():
    stats = pg.PlayerStats(quests_cleared=1, daily_clears=1)
    codes = {a.code for a in pg.new_achievements(stats, set())}
    assert codes == {"first_quest", "first_daily_clear"}
    assert pg.new_achievements(stats, codes) == []


def test_character_pattern_evidence():
    d = date(2026, 11, 8)
    history = [pg.DayActivity(date(2026, 11, 3), 2, 2, 2), pg.DayActivity(d, 2, 2, 3, honest_not_cleared=1)]
    found = {p.skill_key: p for p in pg.character_patterns(history, d)}
    assert set(found) == {"discipline", "accountability", "resilience"}
    assert found["resilience"].note == "Came back after 4 days away"
    assert found["discipline"].idempotency_key == "pattern:discipline:2026-11-08"
    assert pg.character_patterns([pg.DayActivity(d)], d) == []
