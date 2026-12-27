"""The small rule modules behind the six lanes."""
import re
from itertools import combinations
from pathlib import Path

import pytest

from app.domain import goal_path as gp
from app.domain import lane_check as lc
from app.domain import north_star_draft as nsd
from app.domain import return_path as rp
from app.domain.catalogue import ATTRIBUTES, STARTER_TEMPLATES
from app.domain.character import EMBLEM_DAYS, SURPRISES, emblem_stage, next_surprise
from app.domain.enums import LANES, current_lane
from app.domain.lane_suggest import suggest
from app.domain.safety import needs_help_card
from app.domain.whispers import pick

APP = Path(__file__).parents[2] / "app"


def test_old_lane_names_live_only_in_the_map():
    allowed = {"enums.py", "lanes.py", "views.py", "scans.py", "practice.py", "uat_seed.py"}        # the map, the upgrade note, old history, old addresses, a topic key
    for p in APP.rglob("*.py"):
        if "migrations" in p.parts or p.name in allowed:
            continue
        assert not re.search(r"""["'](career|workout|health)["']\s*[:,\])]""", p.read_text().replace('"workout", "stretch"', "").replace('"career", "promotion"', "")), p
    assert [current_lane(k) for k in ("career", "workout", "health", "mind")] == ["work", "body", "body", "mind"]


def test_every_lane_has_a_short_starter_and_glyphs_and_colours_are_distinct():
    for lane in LANES:
        assert any(t.attribute.value == lane and t.estimated_minutes <= 15 for t in STARTER_TEMPLATES), lane
    assert len({a.color for a in ATTRIBUTES.values()}) == len({a.glyph for a in ATTRIBUTES.values()}) == 6


@pytest.mark.parametrize("text", ["I want to end my life", "i don’t want to live", "thinking of killing myself", "want to end it all"])
def test_help_card_shows(text):
    assert needs_help_card("fine", text)


@pytest.mark.parametrize("text", ["I want to end my day early", "this report is killing me", "died laughing", "end of the workday", "", None])
def test_help_card_stays_away(text):
    assert not needs_help_card(text)


def test_emblem_only_grows():
    stages = [emblem_stage(d) for d in range(400)]
    assert stages == sorted(stages) and [stages[d] for d in EMBLEM_DAYS] == [0, 1, 2, 3, 4, 5]


def test_surprise_titles_need_to_be_true():
    assert next_surprise({}, set()) is None and next_surprise({"learning": 3}, set()).code == "open_book"
    assert next_surprise({"learning": 3}, {"open_book"}) is None and len({t.code for t in SURPRISES}) == len(SURPRISES)


def test_whispers_are_short_and_never_comment_on_absence():
    for t in STARTER_TEMPLATES:
        line = pick(t.key, t.attribute.value, t.skill)
        if line:
            assert len(line[1]) <= 90 and not re.search(r"\b(finally|missed|again at last|back on track|good job)\b", line[1].lower())


def test_return_path_ladder():
    assert rp.ladder(45) == (2, 10, 20, 45) and rp.ladder(10) == (2, 10)
    step, status = 0, "active"
    for _ in range(4):
        step, status = rp.on_clear(step, 45)
    assert status == "returned"
    assert rp.on_not_today(3, 0, 45) == (0, 0, "active") and rp.on_not_today(2, 0, 45) == (1, 0, "active")
    assert rp.on_not_today(0, 1, 45) == (0, 2, "active") and rp.on_not_today(0, 2, 45)[2] == "asked"
    lanes = [rp.LaneWeek("work", "focus", 0, 9), rp.LaneWeek("learning", "maintain", 3, 9)]
    assert rp.should_start(lanes, on_break=False, enabled=True) == ("work", "learning")
    assert rp.should_start(lanes, on_break=True, enabled=True) is None and rp.should_start(lanes, on_break=False, enabled=False) is None
    assert rp.should_start([rp.LaneWeek("work", "focus", 0, 3), lanes[1]], on_break=False, enabled=True) is None


def test_forecast_is_a_steady_range_that_time_off_only_widens():
    a = gp.forecast(600, [60, 60, 60, 60], 1.0, "s", False)
    b = gp.forecast(600, [60, 0, 120, 60], 1.0, "s", False)
    assert (a.low_weeks, a.high_weeks) == (10, 10) and b.low_weeks < b.high_weeks and b == gp.forecast(600, [60, 0, 120, 60], 1.0, "s", False)
    assert gp.forecast(600, [0, 0, 0, 0], 1.0, "s", False) is None
    assert gp.weekly_basis([10, 20], 100)[1] is True and gp.weekly_basis([10, 20, 0, 5], 100) == ([10.0, 20.0, 0.0, 5.0], False)


def test_weekly_check_offers_at_most_two_and_needs_two_weeks():
    busy = [lc.LaneActivity(k, "maintain", 6) for k in LANES]
    assert len(lc.check(busy, days_since_start=20, on_break=False)) == 2
    assert lc.check(busy, days_since_start=5, on_break=False) == [] == lc.check(busy, days_since_start=20, on_break=True)
    assert lc.check([lc.LaneActivity("work", "focus", 0)], days_since_start=99, on_break=False) == []     # nothing is ever said about a quiet lane


def test_north_star_drafts_cover_every_pair():
    for a, b in combinations(LANES, 2):
        d = nsd.drafts({a: 3, b: 1})
        assert len(d) == 3 == len(set(d)) and all(len(x) <= 80 for x in d)


def test_lane_suggestion_needs_a_clear_winner():
    assert suggest("Read a book")[0] == "learning" and suggest("run and read") is None and suggest("zzz") is None


def test_every_skill_word_points_at_a_real_skill_in_a_lane_that_knows_the_word():
    from app.domain.lane_suggest import KEYWORDS, SKILL_OF
    for word, (lane, skill) in SKILL_OF.items():
        assert word in KEYWORDS[lane] and skill in {s.key for a in ATTRIBUTES.values() if a.key.value == lane for s in a.skills}, word
