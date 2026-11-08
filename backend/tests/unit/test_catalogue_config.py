import pytest

from app.domain.catalogue import ATTRIBUTES, STARTER_TEMPLATES, skill_count
from app.domain.config import PlanningConfig, ProgressionConfig
from app.domain.enums import ATTRIBUTE_ORDER, AttributeKey, BlockCategory


def test_six_attributes_in_clockwise_order():
    assert [a.value for a in ATTRIBUTE_ORDER] == ["health", "wealth", "wisdom", "connection", "character", "contribution"]
    assert set(ATTRIBUTES) == set(ATTRIBUTE_ORDER)


def test_skill_trees_match_specification():
    assert skill_count() == 35
    assert [s.name for s in ATTRIBUTES[AttributeKey.WEALTH].skills] == [
        "Earning Power", "Financial Literacy", "Investing", "Entrepreneurship", "Financial Discipline"]
    for attr in ATTRIBUTES.values():
        keys = [s.key for s in attr.skills]
        assert len(keys) == len(set(keys)), attr.name


def test_privacy_and_sensitivity_flags():
    intimacy = next(s for s in ATTRIBUTES[AttributeKey.CONNECTION].skills if s.key == "intimacy")
    wellbeing = next(s for s in ATTRIBUTES[AttributeKey.HEALTH].skills if s.key == "mental_wellbeing")
    assert intimacy.private and wellbeing.sensitive
    assert {s.key for s in ATTRIBUTES[AttributeKey.CHARACTER].skills if s.pattern_only} == {
        "discipline", "resilience", "accountability"}


def test_templates_reference_real_skills_and_valid_hosts():
    for t in STARTER_TEMPLATES:
        assert t.skill in {s.key for s in ATTRIBUTES[t.attribute].skills}, t.key
        assert 1 <= t.difficulty <= 5 and 0 < t.minimum_minutes <= t.estimated_minutes
        if t.host_category is not None:
            assert t.host_category in ATTRIBUTES[t.attribute].hostable_in
    assert BlockCategory.SLEEP not in {t.host_category for t in STARTER_TEMPLATES}


def test_config_overrides_merge_dicts_and_reject_unknown_keys():
    cfg = ProgressionConfig.from_overrides({"base_xp_by_difficulty": {5: 200}, "daily_clear_bonus": 40})
    assert cfg.base_xp_by_difficulty[5] == 200 and cfg.base_xp_by_difficulty[1] == 20
    assert cfg.daily_clear_bonus == 40
    with pytest.raises(ValueError):
        PlanningConfig.from_overrides({"not_a_setting": 1})
