"""Core Lanes V1 migration mapping (pure parts; the SQL runs in the integration suite)."""
import importlib.util
from pathlib import Path

from app.domain.catalogue import ATTRIBUTES
from app.domain.enums import ATTRIBUTE_ORDER

_path = Path(__file__).parents[2] / "app/db/migrations/versions/0002_core_lanes_v1.py"
_spec = importlib.util.spec_from_file_location("core_lanes_v1", _path)
mig = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mig)


def _skill(i, attr, key, parent=None, custom=False, player="p"):
    return {"id": i, "player_id": player, "attribute": attr, "key": key, "parent_id": parent, "is_custom": custom}


def test_mapping_covers_new_catalogue_exactly():
    assert mig.LANES == tuple(a.value for a in ATTRIBUTE_ORDER)
    mapped = {(lane, key) for (_, key), lane in mig.SKILL_LANE.items() if lane}
    assert mapped == {(a.value, s.key) for a in ATTRIBUTE_ORDER for s in ATTRIBUTES[a].skills}


def test_skills_map_split_drop_and_follow_parent():
    lanes = mig.skill_lanes([
        _skill(1, "health", "strength"), _skill(2, "health", "recovery"), _skill(3, "character", "courage"),
        _skill(4, "character", "courage_talks", parent=3, custom=True), _skill(5, "wisdom", "creativity"),
        _skill(6, "wealth", "earning_power"), _skill(7, "wealth", "python", parent=6, custom=True),
        _skill(8, "contribution", "open_source", custom=True)])
    assert lanes == {1: ("workout", "strength"), 2: ("health", "recovery"), 3: (None, "courage"),
                     4: (None, "courage_talks"), 5: (None, "creativity"), 6: ("career", "earning_power"),
                     7: ("career", "python"), 8: ("career", "open_source")}


def test_clashing_custom_key_is_renamed_per_player():
    lanes = mig.skill_lanes([_skill(1, "contribution", "knowledge", custom=True), _skill(2, "wisdom", "knowledge"),
                             _skill(3, "contribution", "knowledge", custom=True, player="q")])
    assert lanes[2] == ("career", "knowledge")
    assert lanes[1] == ("career", "knowledge_contribution")
    assert lanes[3] == ("career", "knowledge")


def test_rows_without_skill_use_default_lane():
    assert mig.row_lane("character", None, {}) is None
    assert mig.row_lane("connection", None, {}) == "relationships"
    assert mig.row_lane("health", 9, {9: ("workout", "strength")}) == "workout"


def test_priorities_keep_at_most_two_focus_lanes():
    old = {"health": "focus", "wealth": "focus", "wisdom": "maintain", "connection": "dormant",
           "character": "focus", "contribution": "dormant"}
    assert mig.lane_priorities(old) == {"money": "focus", "career": "grow", "relationships": "dormant",
                                        "workout": "focus", "health": "grow"}
    assert mig.lane_priorities({"wisdom": "focus", "contribution": "maintain"})["career"] == "focus"
