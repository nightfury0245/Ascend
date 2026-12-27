"""Deterministic daily planning engine.

Guarantees (each covered by tests):
  * Nothing is ever scheduled over a protected commitment (sleep, work, …).
  * Focus quests never exceed the day's capacity budget, and never exceed real free time.
  * Life quests run only inside a protected block that may host their attribute
    (exercise → Body, relationship → Relationships, leisure → Mind and Learning) and do not use focus time.
  * Resting lanes receive nothing. Strength and each lane's share of the week so far
    spread attention across the six lanes.
  * Unplaced quests are reported as deferred with a reason; the planner never
    builds a backlog of obligations.
  * Every decision carries a human-readable reason.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from .catalogue import ATTRIBUTES, QuestTemplate
from .config import PlanningConfig
from .enums import (AttributeKey, BlockCategory, Energy, PlanMode, PlanRole, Priority, QuestKind)
from .errors import ValidationFailed
from .progression import DayActivity

DAY = 1440


@dataclass(frozen=True)
class TimeBlock:
    start: time
    end: time               # end <= start means the block crosses midnight
    category: BlockCategory
    label: str


@dataclass(frozen=True)
class DayProfile:
    local_date: date
    timezone: str
    wake: time
    sleep: time             # bedtime; may be after midnight
    focus_minutes: int      # capacity for deliberate practice today
    energy: Energy = Energy.MEDIUM
    preferred_window: str = "evening"   # "morning" | "evening" | "any"
    blocks: tuple[TimeBlock, ...] = ()
    not_before: time | None = None      # when re-planning mid-day


@dataclass(frozen=True)
class AttributeContext:
    key: AttributeKey
    priority: Priority
    share_gap: float = 0.0       # how far the lane is from its weekly share, 0..1. Never shown to the Player


@dataclass(frozen=True)
class Candidate:
    id: str
    title: str
    attribute: AttributeKey
    skill_id: str | None
    kind: QuestKind
    difficulty: int
    estimated_minutes: int
    minimum_minutes: int
    quest_priority: str = "medium"          # low | medium | high | critical
    goal_priority: str | None = None
    goal_pace: float = 1.0                  # the pace chosen on the goal's path changes its share
    deadline: date | None = None
    reschedule_count: int = 0
    host_category: BlockCategory | None = None
    north_star_values: frozenset[str] = frozenset()
    estimate_ratio: float = 1.0             # learned actual/estimate for this skill
    source: str = "user"                    # user | template | recurring
    pinned: bool = False                    # the Player scheduled it for this exact day


@dataclass(frozen=True)
class PlannedItem:
    candidate_id: str
    title: str
    attribute: AttributeKey
    role: PlanRole
    start: datetime          # timezone-aware, Player's local zone
    end: datetime
    minutes: int
    trimmed: bool
    in_protected_block: str | None   # label of the hosting block for life quests
    score: float
    reason: str

    @property
    def start_utc(self) -> datetime:
        return self.start.astimezone(timezone.utc)


@dataclass(frozen=True)
class DailyPlan:
    local_date: date
    mode: PlanMode
    budget_minutes: int
    focus_minutes_planned: int
    items: tuple[PlannedItem, ...]
    notes: tuple[str, ...]
    deferred: tuple[tuple[str, str], ...]    # (candidate_id, reason)
    recovery_triggered: bool = False

    @property
    def core(self) -> tuple[PlannedItem, ...]:
        return tuple(i for i in self.items if i.role == PlanRole.CORE)


@dataclass(frozen=True)
class PlanRequest:
    profile: DayProfile
    attributes: dict[AttributeKey, AttributeContext]
    candidates: tuple[Candidate, ...]
    history: tuple[DayActivity, ...] = ()
    north_star_values: frozenset[str] = frozenset()
    requested_mode: PlanMode | None = None     # Player chose MINIMUM or REST
    recovery_until: date | None = None         # an ongoing recovery protocol
    break_days: frozenset[date] = frozenset()  # time off the Player chose: never counts as being away


# ---------------------------------------------------------------- time windows

def _mins(t: time) -> int:
    return t.hour * 60 + t.minute


def _day_span(p: DayProfile) -> tuple[int, int]:
    start, end = _mins(p.wake), _mins(p.sleep)
    if end <= start:
        end += DAY
    return start, end


def _block_intervals(b: TimeBlock) -> list[tuple[int, int]]:
    s, e = _mins(b.start), _mins(b.end)
    if e <= s:
        e += DAY
    # include the previous and next day's occurrence so overnight blocks are respected
    return [(s - DAY, e - DAY), (s, e), (s + DAY, e + DAY)]


def _subtract(windows: list[tuple[int, int]], cut: tuple[int, int]) -> list[tuple[int, int]]:
    out = []
    for s, e in windows:
        cs, ce = cut
        if ce <= s or cs >= e:
            out.append((s, e))
            continue
        if cs > s:
            out.append((s, cs))
        if ce < e:
            out.append((ce, e))
    return out


def free_windows(p: DayProfile) -> list[tuple[int, int]]:
    """Free minutes-from-local-midnight intervals between waking and sleep, minus every protected block."""
    windows = [_day_span(p)]
    for b in p.blocks:
        for iv in _block_intervals(b):
            windows = _subtract(windows, iv)
    if p.not_before is not None:
        nb = _mins(p.not_before)
        windows = [(max(s, nb), e) for s, e in windows if e > nb]
    return [(s, e) for s, e in windows if e - s >= 5]


def _to_local(p: DayProfile, minute: int) -> datetime:
    tz = ZoneInfo(p.timezone)
    naive = datetime.combine(p.local_date, time(0)) + timedelta(minutes=minute)
    return naive.replace(tzinfo=tz)


def host_windows(p: DayProfile, block: TimeBlock) -> list[tuple[int, int]]:
    """Usable minutes inside a hosting block: within waking hours and clear of every other protected block."""
    s, e = _mins(block.start), _mins(block.end)
    if e <= s:
        e += DAY
    day_start, day_end = _day_span(p)
    windows = [(max(s, day_start), min(e, day_end))]
    windows = [(a, b) for a, b in windows if b > a]
    for other in p.blocks:
        if other is block:
            continue
        for iv in _block_intervals(other):
            windows = _subtract(windows, iv)
    if p.not_before is not None:
        nb = _mins(p.not_before)
        windows = [(max(a, nb), b) for a, b in windows if b > nb]
    return [(a, b) for a, b in windows if b - a >= 5]


def _hosting_blocks(p: DayProfile, attribute: AttributeKey, cfg: PlanningConfig) -> list[TimeBlock]:
    allowed = ATTRIBUTES[attribute].hostable_in
    return [b for b in p.blocks if b.category in allowed and b.category not in cfg.never_host]


# ---------------------------------------------------------------- recovery & capacity

def detect_recovery(history: tuple[DayActivity, ...], today: date, cfg: PlanningConfig,
                    break_days: frozenset[date] = frozenset()) -> tuple[bool, str]:
    past = sorted((d for d in history if d.local_date < today), key=lambda d: d.local_date)
    active = [d for d in past if d.active]
    if active:
        last = active[-1].local_date
        gap = (today - last).days - 1 - sum(last < d < today for d in break_days)
        if gap >= cfg.recovery_gap_days:
            return True, "Welcome back. One small quest today."
    recent = [d for d in past if d.core_planned > 0][-cfg.low_completion_days:]
    if len(recent) == cfg.low_completion_days and all(
            d.core_cleared / d.core_planned < cfg.low_completion_threshold for d in recent):
        return True, "One small quest today."
    return False, ""


def capacity_factor(history: tuple[DayActivity, ...], today: date, cfg: PlanningConfig) -> tuple[float, str | None]:
    window = [d for d in history if today - timedelta(days=7) <= d.local_date < today and d.core_planned > 0]
    if len(window) < 3:
        return 1.0, None
    planned = sum(d.core_planned for d in window)
    cleared = sum(min(d.core_cleared, d.core_planned) for d in window)
    rate = cleared / planned
    if rate >= 0.6:
        return 1.0, None
    factor = max(cfg.capacity_factor_floor, round(rate + 0.3, 2))
    return factor, "Today's plan is a little lighter."


# ---------------------------------------------------------------- scoring

_QUEST_PRIORITY = {"low": 0.25, "medium": 0.5, "high": 0.75, "critical": 1.0}


@dataclass(frozen=True)
class _Scored:
    c: Candidate
    score: float
    minutes: int
    reason: str


def _adjusted_minutes(c: Candidate) -> int:
    ratio = min(1.5, max(0.7, c.estimate_ratio))
    return max(5, int(round(c.estimated_minutes * ratio / 5.0) * 5))


def score_candidate(c: Candidate, ctx: AttributeContext, today: date, values: frozenset[str],
                    cfg: PlanningConfig) -> tuple[float, list[str]]:
    reasons: list[str] = []
    name = ATTRIBUTES[c.attribute].name
    attr_w = cfg.priority_weight[ctx.priority.value]
    if ctx.priority == Priority.FOCUS:
        reasons.append(f"you set {name} to Strong")
    goal_w = min(1.0, cfg.goal_priority_weight.get(c.goal_priority or "", 0.0) * c.goal_pace)
    if c.goal_priority in ("high", "critical"):
        reasons.append("it moves one of your main quests")
    quest_w = _QUEST_PRIORITY.get(c.quest_priority, 0.5)
    urgency = 0.0
    if c.deadline is not None:
        days_left = (c.deadline - today).days
        urgency = 1.0 if days_left <= 0 else max(0.0, 1 - days_left / cfg.deadline_horizon_days)
        if 0 < days_left <= 7:
            reasons.append(f"you wanted it done in {days_left} day{'s' if days_left != 1 else ''}")
    value = 1.0 if c.north_star_values & values else 0.0
    if value:
        reasons.append(f"it serves your North Star value {sorted(c.north_star_values & values)[0]}")
    resched = min(c.reschedule_count, 3) / 3
    if c.pinned:
        reasons.insert(0, "you scheduled it for today")
    score = (cfg.w_attr * attr_w + cfg.w_goal * goal_w + cfg.w_quest * quest_w + cfg.w_deadline * urgency
             + cfg.w_share * ctx.share_gap + cfg.w_value * value - cfg.w_resched * resched + (cfg.w_pinned if c.pinned else 0.0))
    return round(score, 4), reasons


def _reason_text(reasons: list[str], fallback: str) -> str:
    if not reasons:
        return fallback
    text = ", ".join(reasons[:3])
    return text[0].upper() + text[1:] + "."


# ---------------------------------------------------------------- the planner

def plan_day(req: PlanRequest, cfg: PlanningConfig | None = None) -> DailyPlan:
    cfg = cfg or PlanningConfig()
    p = req.profile
    if p.focus_minutes < 0:
        raise ValidationFailed("Focus minutes can't be negative.")
    ZoneInfo(p.timezone)  # raises for unknown zones
    today = p.local_date
    notes: list[str] = []
    deferred: list[tuple[str, str]] = []

    if req.requested_mode == PlanMode.REST:
        return DailyPlan(today, PlanMode.REST, 0, 0, (), ("Rest day.",), ())

    recovering, why = detect_recovery(req.history, today, cfg, req.break_days)
    ongoing = req.recovery_until is not None and today <= req.recovery_until
    mode = PlanMode.NORMAL
    if recovering or ongoing:
        mode = PlanMode.RECOVERY
        notes.append(why or "One small quest today.")
    if req.requested_mode == PlanMode.MINIMUM or p.focus_minutes < cfg.minimum_day_threshold:
        mode = PlanMode.MINIMUM
    elif mode == PlanMode.NORMAL and p.energy == Energy.LOW:
        mode = PlanMode.LOW_ENERGY

    factor, factor_note = capacity_factor(req.history, today, cfg)
    budget = int(p.focus_minutes * factor)
    if factor_note and mode in (PlanMode.NORMAL, PlanMode.LOW_ENERGY):
        notes.append(factor_note)
    if mode == PlanMode.RECOVERY and budget > cfg.recovery_budget_cap:
        budget = cfg.recovery_budget_cap
        notes.append(f"Focus time is capped at {cfg.recovery_budget_cap} minutes while you ease back in.")

    windows = free_windows(p)
    free_total = sum(e - s for s, e in windows)
    if budget > free_total:
        notes.append(f"Your protected time leaves {free_total} free minutes today, so the plan fits inside that.")
        budget = free_total
    if p.blocks:
        notes.append("Protected time is never scheduled over: " + ", ".join(sorted({b.label for b in p.blocks})) + ".")

    # eligible, scored candidates
    scored: list[_Scored] = []
    for c in req.candidates:
        ctx = req.attributes.get(c.attribute)
        if ctx is None or ctx.priority == Priority.DORMANT:
            deferred.append((c.id, f"{ATTRIBUTES[c.attribute].name} is Resting."))
            continue
        if not 1 <= c.difficulty <= 5 or c.estimated_minutes <= 0 or c.minimum_minutes <= 0:
            deferred.append((c.id, "Quest data is incomplete."))
            continue
        s, reasons = score_candidate(c, ctx, today, req.north_star_values, cfg)
        minutes = _adjusted_minutes(c)
        if minutes != c.estimated_minutes:
            reasons.append(f"the estimate is adjusted to {minutes} min from your past timings")
        scored.append(_Scored(c, s, minutes, _reason_text(reasons, "A small share of your week.")))
    scored.sort(key=lambda x: (-x.score, x.c.minimum_minutes, x.c.id))

    if mode == PlanMode.MINIMUM:
        return _minimum_plan(req, cfg, scored, windows, notes, deferred, recovering)

    trim = mode in (PlanMode.LOW_ENERGY, PlanMode.RECOVERY)
    if mode == PlanMode.LOW_ENERGY:
        notes.append("Energy is low: core quests are trimmed to their essential version and difficulty is held.")

    items_spec: list[tuple[_Scored, PlanRole, int, bool, TimeBlock | None]] = []
    used_ids: set[str] = set()

    # 1. life quests inside protected blocks that can host them (no focus time used)
    taken_blocks: set[str] = set()
    for sc in scored:
        c = sc.c
        if c.host_category is None or c.kind == QuestKind.EXPLORATION:
            continue
        for b in _hosting_blocks(p, c.attribute, cfg):
            if b.label in taken_blocks or b.category != c.host_category:
                continue
            usable = host_windows(p, b)
            length = max((w[1] - w[0] for w in usable), default=0)
            minutes = c.minimum_minutes if trim else sc.minutes
            if minutes > length:
                minutes = c.minimum_minutes
            if minutes > length:
                continue
            role = PlanRole.OPTIONAL if (mode == PlanMode.RECOVERY or c.kind != QuestKind.DAILY) else PlanRole.CORE
            items_spec.append((sc, role, minutes, minutes < sc.minutes, b))
            taken_blocks.add(b.label)
            used_ids.add(c.id)
            break

    # 2. core focus quests
    core_budget = budget if mode == PlanMode.RECOVERY else int(budget * cfg.core_share_of_budget)
    max_core = 1 if mode == PlanMode.RECOVERY else cfg.max_core
    spent = 0
    per_attr: dict[AttributeKey, int] = {}
    per_skill: dict[str, int] = {}
    core_kinds = {QuestKind.DAILY, QuestKind.MAIN}
    pool = [sc for sc in scored if sc.c.id not in used_ids and sc.c.kind in core_kinds]
    if mode in (PlanMode.LOW_ENERGY, PlanMode.RECOVERY):
        pool = [sc for sc in pool if sc.c.difficulty <= 4]
    core_count = 0
    while core_count < max_core:
        best, best_val, best_minutes, best_trim = None, -1e9, 0, False
        for sc in pool:
            if sc.c.id in used_ids:
                continue
            if sc.c.skill_id and per_skill.get(sc.c.skill_id, 0) >= cfg.max_per_skill:
                continue
            minutes, trimmed = (sc.c.minimum_minutes, True) if trim else (sc.minutes, False)
            if spent + minutes > core_budget:
                if not trimmed and spent + sc.c.minimum_minutes <= core_budget:
                    minutes, trimmed = sc.c.minimum_minutes, True
                else:
                    continue
            val = sc.score * cfg.same_attribute_decay ** per_attr.get(sc.c.attribute, 0)
            if val > best_val:
                best, best_val, best_minutes, best_trim = sc, val, minutes, trimmed
        if best is None:
            break
        items_spec.append((best, PlanRole.CORE, best_minutes, best_trim, None))
        used_ids.add(best.c.id)
        spent += best_minutes + cfg.transition_minutes
        per_attr[best.c.attribute] = per_attr.get(best.c.attribute, 0) + 1
        if best.c.skill_id:
            per_skill[best.c.skill_id] = per_skill.get(best.c.skill_id, 0) + 1
        core_count += 1

    # 3. optional and exploration quests (normal days only)
    if mode == PlanMode.NORMAL:
        optional_count = 0
        for sc in scored:
            if optional_count >= cfg.max_optional:
                break
            if sc.c.id in used_ids or sc.c.kind not in (QuestKind.SIDE, QuestKind.CHALLENGE):
                continue
            if sc.c.kind == QuestKind.CHALLENGE and p.energy != Energy.HIGH:
                continue
            if spent + sc.minutes > budget:
                continue
            items_spec.append((sc, PlanRole.OPTIONAL, sc.minutes, False, None))
            used_ids.add(sc.c.id)
            spent += sc.minutes + cfg.transition_minutes
            optional_count += 1
        for sc in scored:
            if sc.c.kind == QuestKind.EXPLORATION and sc.c.id not in used_ids:
                if spent + sc.c.minimum_minutes <= budget:
                    items_spec.append((sc, PlanRole.EXPLORATION, sc.c.minimum_minutes, sc.c.minimum_minutes < sc.minutes, None))
                    used_ids.add(sc.c.id)
                    spent += sc.c.minimum_minutes
                break
    elif mode == PlanMode.LOW_ENERGY:
        notes.append("Extra quests take the day off.")
    elif mode == PlanMode.RECOVERY:
        notes.append("Extra quests come back in a few days.")

    if not items_spec:
        notes.append("Nothing fits today.")

    items = _schedule(p, items_spec, windows, cfg, deferred)
    for sc in scored:
        if sc.c.id not in used_ids and all(d[0] != sc.c.id for d in deferred):
            deferred.append((sc.c.id, "It stays available."))
    focus_planned = sum(i.minutes for i in items if i.in_protected_block is None)
    return DailyPlan(today, mode, budget, focus_planned, tuple(items), tuple(notes), tuple(deferred), recovering)


def _schedule(p: DayProfile, specs, windows: list[tuple[int, int]], cfg: PlanningConfig,
              deferred: list[tuple[str, str]]) -> list[PlannedItem]:
    """Place focus quests into free windows (preferred part of day first) and life quests into their blocks."""
    order = sorted(windows, key=lambda w: w[0], reverse=(p.preferred_window == "evening"))
    cursor = {w: w[0] for w in order}
    items: list[PlannedItem] = []
    role_rank = {PlanRole.CORE: 0, PlanRole.OPTIONAL: 1, PlanRole.EXPLORATION: 2, PlanRole.MINIMUM_OPTION: 0}
    for sc, role, minutes, trimmed, block in sorted(specs, key=lambda s: (role_rank[s[1]], -s[0].score)):
        if block is not None:
            start = next(w[0] for w in host_windows(p, block) if w[1] - w[0] >= minutes)
            items.append(PlannedItem(sc.c.id, sc.c.title, sc.c.attribute, role, _to_local(p, start),
                                     _to_local(p, start + minutes), minutes, trimmed, block.label, sc.score,
                                     sc.reason + f" Runs inside your protected {block.label.lower()} time."))
            continue
        placed = False
        for w in order:
            begin = cursor[w]
            if begin + minutes <= w[1]:
                reason = sc.reason + (" Trimmed to its essential version to fit today." if trimmed else "")
                items.append(PlannedItem(sc.c.id, sc.c.title, sc.c.attribute, role, _to_local(p, begin),
                                         _to_local(p, begin + minutes), minutes, trimmed, None, sc.score, reason))
                cursor[w] = begin + minutes + cfg.transition_minutes
                placed = True
                break
        if not placed:
            deferred.append((sc.c.id, f"No free window of {minutes} minutes today."))
    items.sort(key=lambda i: i.start)
    return items


def _minimum_plan(req: PlanRequest, cfg: PlanningConfig, scored: list[_Scored], windows, notes, deferred,
                  recovering: bool) -> DailyPlan:
    p = req.profile
    cap = min(cfg.minimum_day_max_minutes, p.focus_minutes)
    if cap < 5:
        notes.append("No quest time today, so it's a rest day.")
        return DailyPlan(p.local_date, PlanMode.REST, 0, 0, (), tuple(notes), tuple(deferred), recovering)
    notes.append("Any one of these is plenty today. Pick the one that fits.")
    options = [sc for sc in scored if sc.c.minimum_minutes <= cap
               and sc.c.kind != QuestKind.EXPLORATION][: cfg.minimum_day_options]
    items: list[PlannedItem] = []
    for sc in options:
        m = sc.c.minimum_minutes
        window = next((w for w in windows if w[1] - w[0] >= m), None)
        if window is None:
            deferred.append((sc.c.id, f"No free window of {m} minutes today."))
            continue
        items.append(PlannedItem(sc.c.id, sc.c.title, sc.c.attribute, PlanRole.MINIMUM_OPTION,
                                 _to_local(p, window[0]), _to_local(p, window[0] + m), m, m < sc.minutes, None,
                                 sc.score, sc.reason))
    if not items:
        notes.append("No quest is short enough. A ten-minute walk counts too.")
    return DailyPlan(p.local_date, PlanMode.MINIMUM, cap, max((i.minutes for i in items), default=0),
                     tuple(items), tuple(notes), tuple(deferred), recovering)


# ---------------------------------------------------------------- templates → candidates

def weekly_targets(weekly_minutes: int, priorities: dict[AttributeKey, Priority], cfg: PlanningConfig) -> dict[AttributeKey, int]:
    """Minutes a week per lane: the Player's time × the lane's strength ÷ all strengths. Time is the limit, not the number of lanes."""
    total = sum(cfg.priority_weight[p.value] for p in priorities.values())
    return {k: (max(5, round(weekly_minutes * cfg.priority_weight[p.value] / total / 5) * 5) if cfg.priority_weight[p.value] and weekly_minutes else 0)
            for k, p in priorities.items()}


def eligible_templates(templates: tuple[QuestTemplate, ...], priorities: dict[AttributeKey, Priority], awakened_skills: set[tuple[AttributeKey, str]],
                       private_skills: set[tuple[AttributeKey, str]] = frozenset()) -> tuple[QuestTemplate, ...]:
    """Awakened, non-private skills in lanes that aren't Resting. A lane where nothing is awake yet may offer any of its
    starters: clearing one is how its first skill wakes up."""
    started = {k for k, _ in awakened_skills}
    return tuple(t for t in templates if priorities.get(t.attribute, Priority.DORMANT) != Priority.DORMANT
                 and (t.attribute, t.skill) not in private_skills and ((t.attribute, t.skill) in awakened_skills or t.attribute not in started))


def candidates_from_templates(templates: tuple[QuestTemplate, ...], priorities: dict[AttributeKey, Priority],
                              awakened_skills: set[tuple[AttributeKey, str]], covered_attributes: set[AttributeKey],
                              private_skills: set[tuple[AttributeKey, str]] = frozenset()) -> tuple[Candidate, ...]:
    """Offer starter quests for lanes the Player has no quests for yet."""
    out = []
    for t in eligible_templates(templates, priorities, awakened_skills, private_skills):
        if t.attribute in covered_attributes:
            continue
        out.append(Candidate(id=f"template:{t.key}", title=t.title, attribute=t.attribute, skill_id=f"{t.attribute.value}.{t.skill}",
                             kind=t.kind, difficulty=t.difficulty, estimated_minutes=t.estimated_minutes,
                             minimum_minutes=t.minimum_minutes, quest_priority="low", host_category=t.host_category,
                             source="template"))
    return tuple(out)


def with_overrides(profile: DayProfile, **changes) -> DayProfile:
    return replace(profile, **changes)
