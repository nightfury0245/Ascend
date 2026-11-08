import random
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from app.domain.catalogue import STARTER_TEMPLATES
from app.domain.config import PlanningConfig
from app.domain.enums import (AttributeKey as A, BlockCategory as B, Energy, PlanMode, PlanRole, Priority,
                              QuestKind)
from app.domain.errors import ValidationFailed
from app.domain.planning import (AttributeContext, Candidate, DayProfile, PlanRequest, TimeBlock,
                                 candidates_from_templates, capacity_factor, detect_recovery, free_windows,
                                 plan_day)
from app.domain.progression import DayActivity

DAY = date(2026, 11, 9)  # Monday
CFG = PlanningConfig()

BLOCKS = (
    TimeBlock(time(23, 30), time(7, 0), B.SLEEP, "Sleep"),
    TimeBlock(time(10, 0), time(19, 0), B.WORK, "Work"),
    TimeBlock(time(19, 30), time(20, 30), B.EXERCISE, "Gym"),
    TimeBlock(time(20, 45), time(21, 30), B.RELATIONSHIP, "Dinner"),
    TimeBlock(time(22, 30), time(23, 30), B.LEISURE, "Wind down"),
)


def profile(**kw):
    base = dict(local_date=DAY, timezone="Asia/Kolkata", wake=time(7, 0), sleep=time(23, 30), focus_minutes=110,
                energy=Energy.MEDIUM, preferred_window="evening", blocks=BLOCKS)
    base.update(kw)
    return DayProfile(**base)


def attrs(**prios):
    default = {A.HEALTH: Priority.GROW, A.WEALTH: Priority.FOCUS, A.WISDOM: Priority.GROW,
               A.CONNECTION: Priority.MAINTAIN, A.CHARACTER: Priority.GROW, A.CONTRIBUTION: Priority.DORMANT}
    default.update({A(k): v for k, v in prios.items()})
    return {k: AttributeContext(k, v, days_since_evidence=2) for k, v in default.items()}


def cand(id, attr=A.WEALTH, kind=QuestKind.DAILY, minutes=45, minimum=20, difficulty=3, **kw):
    return Candidate(id=id, title=id, attribute=attr, skill_id=kw.pop("skill", f"{attr.value}.{id}"), kind=kind,
                     difficulty=difficulty, estimated_minutes=minutes, minimum_minutes=minimum, **kw)


CANDS = (
    cand("graph", minutes=60, minimum=30, goal_priority="critical", quest_priority="high"),
    cand("index", minutes=35, minimum=15, goal_priority="critical"),
    cand("tempo", attr=A.HEALTH, minutes=25, minimum=20, host_category=B.EXERCISE),
    cand("read", attr=A.WISDOM, minutes=30, minimum=15),
    cand("echo", attr=A.WISDOM, kind=QuestKind.SIDE, minutes=15, minimum=10),
    cand("call", attr=A.CONNECTION, kind=QuestKind.SIDE, minutes=15, minimum=10, host_category=B.RELATIONSHIP),
    cand("build", attr=A.CONTRIBUTION, minutes=45, minimum=20),
    cand("hard", kind=QuestKind.CHALLENGE, minutes=45, minimum=45, difficulty=5),
    cand("draw", attr=A.WISDOM, kind=QuestKind.EXPLORATION, minutes=20, minimum=15),
)


def plan(**kw):
    req = dict(profile=profile(), attributes=attrs(), candidates=CANDS)
    req.update(kw)
    return plan_day(PlanRequest(**req), CFG)


def _protected_minutes(p):
    tz = ZoneInfo(p.timezone)
    spans = []
    for b in p.blocks:
        for offset in (-1, 0, 1):
            d = p.local_date + timedelta(days=offset)
            s = datetime.combine(d, b.start, tz)
            e = datetime.combine(d if b.end > b.start else d + timedelta(days=1), b.end, tz)
            spans.append((s, e, b.label))
    return spans


def assert_no_protected_overlap(result, p):
    spans = _protected_minutes(p)
    for item in result.items:
        if item.in_protected_block:
            hosts = [(s, e) for s, e, label in spans if label == item.in_protected_block]
            assert any(s <= item.start and item.end <= e for s, e in hosts), f"{item.title} leaks outside its block"
        for s, e, label in spans:
            if label == item.in_protected_block:
                continue
            assert item.end <= s or item.start >= e, f"{item.title} overlaps {label}"


# ---- core guarantees --------------------------------------------------------

def test_normal_day_respects_budget_priorities_and_protected_time():
    r = plan()
    assert r.mode == PlanMode.NORMAL
    assert_no_protected_overlap(r, profile())
    assert r.focus_minutes_planned <= 110
    titles = {i.title for i in r.core}
    assert {"graph", "index"} <= titles                      # Focus attribute leads
    tempo = next(i for i in r.items if i.title == "tempo")
    assert tempo.in_protected_block == "Gym" and tempo.role == PlanRole.CORE
    assert all(i.attribute != A.CONTRIBUTION for i in r.items)  # Dormant gets nothing
    assert any(d[0] == "build" and "Dormant" in d[1] for d in r.deferred)
    assert "hard" not in {i.title for i in r.items}            # challenge only on high energy
    assert all(i.reason for i in r.items)


def test_items_never_overlap_each_other():
    r = plan()
    focus = sorted((i for i in r.items if i.in_protected_block is None), key=lambda i: i.start)
    for a, b in zip(focus, focus[1:]):
        assert a.end <= b.start


def test_never_schedules_over_protected_time_randomised():
    rng = random.Random(7)
    cats = [B.SLEEP, B.WORK, B.EXERCISE, B.RELATIONSHIP, B.LEISURE, B.OTHER]
    for _ in range(300):
        blocks = []
        for _ in range(rng.randint(0, 5)):
            s = time(rng.randint(0, 23), rng.choice([0, 15, 30, 45]))
            e = time(rng.randint(0, 23), rng.choice([0, 15, 30, 45]))
            if s != e:
                blocks.append(TimeBlock(s, e, rng.choice(cats), f"B{len(blocks)}"))
        p = profile(blocks=tuple(blocks), focus_minutes=rng.randint(0, 300),
                    energy=rng.choice(list(Energy)), wake=time(rng.randint(5, 9), 0), sleep=time(rng.choice([22, 23, 0, 1]), 0))
        cands = tuple(cand(f"c{i}", attr=rng.choice(list(A)), kind=rng.choice(list(QuestKind)),
                           minutes=rng.choice([10, 20, 30, 45, 60, 90]), minimum=10,
                           host_category=rng.choice([None, B.EXERCISE, B.RELATIONSHIP, B.SLEEP]))
                      for i in range(rng.randint(0, 10)))
        r = plan_day(PlanRequest(p, attrs(), cands), CFG)
        assert_no_protected_overlap(r, p)
        free = sum(e - s for s, e in free_windows(p))
        assert r.focus_minutes_planned <= max(p.focus_minutes, 0) and r.focus_minutes_planned <= free
        for i in r.items:
            if i.in_protected_block:
                block = next(b for b in blocks if b.label == i.in_protected_block)
                assert block.category in (B.EXERCISE, B.RELATIONSHIP)   # sleep/work/leisure never host


def test_life_quests_need_a_matching_block():
    no_gym = tuple(b for b in BLOCKS if b.category != B.EXERCISE)
    r = plan(profile=profile(blocks=no_gym))
    tempo = next((i for i in r.items if i.title == "tempo"), None)
    assert tempo is None or tempo.in_protected_block is None   # falls back to focus time, never another block


def test_focus_attribute_redistribution_prefers_diversity():
    many = tuple(cand(f"w{i}", minutes=20, minimum=10) for i in range(5)) + (cand("r", attr=A.WISDOM, minutes=20, minimum=10),)
    r = plan(candidates=many)
    assert any(i.attribute == A.WISDOM for i in r.core)   # same-attribute decay lets Grow attributes in


def test_max_per_skill_is_respected():
    same_skill = tuple(cand(f"g{i}", minutes=20, minimum=10, skill="wealth.graphs") for i in range(4))
    r = plan(candidates=same_skill)
    assert sum(1 for i in r.core if i.attribute == A.WEALTH) <= CFG.max_per_skill


# ---- modes --------------------------------------------------------------------

def test_low_energy_trims_and_drops_optional():
    r = plan(profile=profile(energy=Energy.LOW, focus_minutes=45))
    assert r.mode == PlanMode.LOW_ENERGY
    assert all(i.trimmed or i.minutes <= 20 for i in r.items)
    assert all(i.role != PlanRole.OPTIONAL or i.in_protected_block for i in r.items)
    assert any("Energy is low" in n for n in r.notes)


def test_high_energy_offers_challenge():
    r = plan(profile=profile(energy=Energy.HIGH, focus_minutes=240))
    assert "hard" in {i.title for i in r.items if i.role == PlanRole.OPTIONAL}


def test_minimum_day_offers_short_options():
    r = plan(profile=profile(focus_minutes=20))
    assert r.mode == PlanMode.MINIMUM
    assert 1 <= len(r.items) <= CFG.minimum_day_options
    assert all(i.role == PlanRole.MINIMUM_OPTION and i.minutes <= CFG.minimum_day_max_minutes for i in r.items)


def test_zero_focus_time_becomes_a_rest_day_not_a_quest():
    r = plan(profile=profile(focus_minutes=0))
    assert r.mode == PlanMode.REST and r.items == ()


def test_requested_rest_day_is_empty():
    r = plan(requested_mode=PlanMode.REST)
    assert r.mode == PlanMode.REST and r.items == ()


def test_recovery_after_a_gap_caps_budget_and_core():
    hist = (DayActivity(DAY - timedelta(days=4), 2, 2, 2),)
    r = plan(history=hist)
    assert r.mode == PlanMode.RECOVERY and r.recovery_triggered
    assert r.budget_minutes <= CFG.recovery_budget_cap
    assert len(r.core) == 1
    assert all(i.role != PlanRole.OPTIONAL or i.in_protected_block for i in r.items)
    assert "Welcome back" in r.notes[0]


def test_recovery_after_low_completion_streak():
    hist = tuple(DayActivity(DAY - timedelta(days=d), 3, 1, 1) for d in (1, 2, 3))
    recovering, why = detect_recovery(hist, DAY, CFG)
    assert recovering and "Fewer than half" in why


def test_ongoing_recovery_continues_until_date():
    r = plan(recovery_until=DAY + timedelta(days=1))
    assert r.mode == PlanMode.RECOVERY and not r.recovery_triggered


def test_capacity_shrinks_after_a_weak_week():
    hist = tuple(DayActivity(DAY - timedelta(days=d), 3, 1, 1) for d in (2, 4, 6))
    f, note = capacity_factor(hist, DAY, CFG)
    assert f < 1 and note
    assert capacity_factor((), DAY, CFG) == (1.0, None)


# ---- scoring signals -----------------------------------------------------------

def test_deadline_and_neglect_raise_priority_with_reasons():
    a = attrs()
    a[A.CONNECTION] = AttributeContext(A.CONNECTION, Priority.MAINTAIN, days_since_evidence=19)
    quiet = cand("call_home", attr=A.CONNECTION, minutes=15, minimum=10)
    urgent = cand("tax", attr=A.WEALTH, minutes=30, minimum=15, deadline=DAY + timedelta(days=2))
    r = plan(attributes=a, candidates=(quiet, urgent, cand("x", attr=A.WISDOM, minutes=30, minimum=15)))
    by = {i.title: i for i in r.items}
    assert "quiet for 19 days" in by["call_home"].reason
    assert "deadline is in 2 days" in by["tax"].reason


def test_learned_estimates_change_planned_minutes():
    slow = cand("slow", minutes=40, minimum=20, estimate_ratio=1.5)
    r = plan(candidates=(slow,))
    assert r.items[0].minutes == 60 and "adjusted to 60" in r.items[0].reason


def test_unplaced_candidates_are_deferred_not_backlogged():
    big = tuple(cand(f"b{i}", attr=A.WISDOM, minutes=90, minimum=60) for i in range(4))
    r = plan(candidates=big)
    planned = {i.candidate_id for i in r.items}
    assert {d[0] for d in r.deferred} | planned == {c.id for c in big}


# ---- time & validation -----------------------------------------------------------

def test_dst_day_converts_to_correct_utc():
    p = DayProfile(local_date=date(2026, 3, 8), timezone="America/New_York", wake=time(7, 0), sleep=time(23, 0),
                   focus_minutes=60, preferred_window="morning")
    r = plan_day(PlanRequest(p, attrs(), (cand("m", minutes=30, minimum=15),)), CFG)
    item = r.items[0]
    assert item.start.utcoffset() == timedelta(hours=-4)          # after spring-forward
    assert item.start_utc == datetime(2026, 3, 8, 11, 0, tzinfo=timezone.utc)


def test_overnight_sleep_and_not_before():
    p = profile(blocks=(TimeBlock(time(23, 0), time(8, 0), B.SLEEP, "Sleep"),), wake=time(6, 0), sleep=time(1, 0),
                not_before=time(21, 0), preferred_window="morning")
    windows = free_windows(p)
    assert windows == [(21 * 60, 23 * 60)]


def test_invalid_input_rejected():
    with pytest.raises(ValidationFailed):
        plan(profile=profile(focus_minutes=-5))
    with pytest.raises(Exception):
        plan(profile=profile(timezone="Mars/Olympus"))


def test_templates_only_for_awakened_prioritised_attributes():
    prios = {A.HEALTH: Priority.GROW, A.CONNECTION: Priority.MAINTAIN, A.CONTRIBUTION: Priority.DORMANT,
             A.WEALTH: Priority.FOCUS, A.WISDOM: Priority.GROW, A.CHARACTER: Priority.GROW}
    awakened = {(A.HEALTH, "recovery"), (A.CONNECTION, "family"), (A.CONTRIBUTION, "creation"), (A.CONNECTION, "intimacy")}
    out = candidates_from_templates(STARTER_TEMPLATES, prios, awakened, covered_attributes={A.WEALTH},
                                    private_skills={(A.CONNECTION, "intimacy")})
    keys = {c.id for c in out}
    assert keys == {"template:health.walk", "template:connection.call_family"}
    assert all(c.source == "template" and c.quest_priority == "low" for c in out)


def test_quest_pinned_to_today_outranks_system_suggestions():
    from app.domain.config import PlanningConfig
    from app.domain.enums import AttributeKey, Priority, QuestKind
    from app.domain.planning import AttributeContext, Candidate, score_candidate
    ctx = AttributeContext(AttributeKey.HEALTH, Priority.MAINTAIN, 1)
    base = dict(title="t", attribute=AttributeKey.HEALTH, skill_id=None, kind=QuestKind.DAILY, difficulty=2,
                estimated_minutes=20, minimum_minutes=10)
    pinned, reasons = score_candidate(Candidate(id="a", pinned=True, quest_priority="low", **base), ctx, date(2026, 1, 1), frozenset(), PlanningConfig())
    plain, _ = score_candidate(Candidate(id="b", quest_priority="critical", **base), ctx, date(2026, 1, 1), frozenset(), PlanningConfig())
    assert pinned > plain and reasons[0] == "you scheduled it for today"
