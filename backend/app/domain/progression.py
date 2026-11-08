"""Deterministic progression engine.

Three separate measures (see docs/ARCHITECTURE.md §Progression):
  * XP and levels reward effort. Computed by `quest_xp` and `level_from_xp`.
  * Skill states and attribute development reflect evidence only.
    Computed by `evaluate_skill_state` and `development_score`.
  * Rank reflects cleared trials and proofs. Computed by `compute_rank`.

Nothing here touches the database or the clock: callers pass `now` and data in.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Callable, Iterable

from .config import ProgressionConfig, SkillRule
from .enums import (ATTRIBUTE_ORDER, RANK_ORDER, AttributeKey, EvidenceKind, HelpLevel, QuestKind,
                    QuestOutcome, Rank, SkillState)
from .errors import DuplicateAward, ValidationFailed

# ---------------------------------------------------------------- levels


def xp_to_next_level(level: int, base: int, exponent: float) -> int:
    if level < 1:
        raise ValueError("level starts at 1")
    return max(1, round(base * level ** exponent))


@dataclass(frozen=True)
class LevelInfo:
    level: int
    total_xp: int
    xp_into_level: int
    xp_for_next: int        # size of the current level band

    @property
    def fraction(self) -> float:
        return self.xp_into_level / self.xp_for_next if self.xp_for_next else 1.0


def level_from_xp(total_xp: int, base: int, exponent: float, max_level: int = 200) -> LevelInfo:
    if total_xp < 0:
        raise ValidationFailed("XP can't be negative.")
    level, remaining = 1, total_xp
    while level < max_level:
        need = xp_to_next_level(level, base, exponent)
        if remaining < need:
            return LevelInfo(level, total_xp, remaining, need)
        remaining -= need
        level += 1
    return LevelInfo(max_level, total_xp, 0, 0)


def player_level(total_xp: int, cfg: ProgressionConfig) -> LevelInfo:
    return level_from_xp(total_xp, cfg.level_base, cfg.level_exponent, cfg.max_level)


def attribute_level(attr_xp: int, cfg: ProgressionConfig) -> LevelInfo:
    return level_from_xp(attr_xp, cfg.attribute_level_base, cfg.level_exponent, cfg.max_level)


# ---------------------------------------------------------------- XP awards

_HELP_RANK = {HelpLevel.NONE: 0, HelpLevel.HINT: 1, HelpLevel.SOLUTION: 2}


@dataclass(frozen=True)
class QuestAwardInput:
    quest_id: str
    kind: QuestKind
    difficulty: int                    # 1..5
    estimated_minutes: int
    outcome: QuestOutcome
    was_started: bool                  # honest-attempt XP needs a started quest
    help: HelpLevel | None = None      # None when "help" doesn't apply to the quest
    skill_verified_state: SkillState = SkillState.UNDISCOVERED
    same_skill_completions_today: int = 0   # completions of this skill earlier the same local day
    xp_earned_today: int = 0                # XP already earned this local day (all sources)


@dataclass(frozen=True)
class XPAward:
    amount: int
    idempotency_key: str
    lines: tuple[tuple[str, str], ...]  # human-readable breakdown, shown in the reward panel


def quest_award_key(quest_id: str) -> str:
    return f"quest:{quest_id}:completion"


def quest_xp(inp: QuestAwardInput, cfg: ProgressionConfig) -> XPAward:
    if not 1 <= inp.difficulty <= 5:
        raise ValidationFailed("Difficulty must be between 1 and 5.", difficulty=inp.difficulty)
    if inp.estimated_minutes <= 0:
        raise ValidationFailed("Estimated minutes must be positive.")
    key = quest_award_key(inp.quest_id)
    lines: list[tuple[str, str]] = []

    if inp.outcome == QuestOutcome.NOT_CLEARED:
        amount = cfg.honest_attempt_xp if inp.was_started else 0
        lines.append(("Recorded honestly" if amount else "Not started, not cleared", str(amount)))
        return XPAward(amount, key, tuple(lines + [("Total", f"+{amount} XP")]))

    if inp.estimated_minutes < cfg.min_estimate_for_formula:
        amount = round(cfg.tiny_quest_xp * cfg.outcome_multiplier[inp.outcome.value])
        lines.append(("Quick quest", str(amount)))
        return XPAward(amount, key, tuple(lines + [("Total", f"+{amount} XP")]))

    base = cfg.base_xp_by_difficulty[inp.difficulty]
    duration = min(cfg.duration_cap, max(cfg.duration_floor,
                                         cfg.duration_floor + cfg.duration_slope * inp.estimated_minutes / 60))
    value = base * duration
    lines.append((f"Base · difficulty {inp.difficulty}, {inp.estimated_minutes} min estimate", f"{round(value)}"))

    om = cfg.outcome_multiplier[inp.outcome.value]
    if om != 1.0:
        lines.append(("Partly cleared", f"×{om:g}"))
    value *= om

    if inp.help is not None:
        hm = cfg.help_multiplier[inp.help.value]
        lines.append(({HelpLevel.NONE: "On your own", HelpLevel.HINT: "Used a hint",
                       HelpLevel.SOLUTION: "Needed the solution"}[inp.help], f"×{hm:g}"))
        value *= hm

    km = cfg.kind_multiplier[inp.kind.value]
    if km != 1.0:
        lines.append((f"{inp.kind.value.capitalize()} quest", f"×{km:g}"))
    value *= km

    floor = max(1, int(inp.skill_verified_state) - 1)
    if inp.difficulty < floor:
        lines.append(("Below your level for this skill", f"×{cfg.below_level_multiplier:g}"))
        value *= cfg.below_level_multiplier

    if inp.same_skill_completions_today > 0:
        decay = 1 / (1 + cfg.same_skill_daily_decay * inp.same_skill_completions_today)
        lines.append((f"Same skill again today (#{inp.same_skill_completions_today + 1})", f"×{decay:.2f}"))
        value *= decay

    amount = _apply_daily_cap(round(value), inp.xp_earned_today, cfg)
    if amount != round(value):
        lines.append(("Past today's soft cap", f"×{cfg.over_cap_multiplier:g} on the excess"))
    lines.append(("Total", f"+{amount} XP"))
    return XPAward(amount, key, tuple(lines))


def _apply_daily_cap(raw: int, earned_today: int, cfg: ProgressionConfig) -> int:
    headroom = max(0, cfg.daily_soft_cap - earned_today)
    if raw <= headroom:
        return raw
    return headroom + round((raw - headroom) * cfg.over_cap_multiplier)


def bonus_award(kind: str, ref: str, cfg: ProgressionConfig) -> XPAward:
    amounts = {"daily_clear": cfg.daily_clear_bonus, "milestone": cfg.milestone_bonus,
               "goal": cfg.goal_completion_bonus, "skill_advance": cfg.skill_advance_bonus}
    if kind not in amounts:
        raise ValidationFailed(f"Unknown bonus kind {kind!r}.")
    amount = amounts[kind]
    labels = {"daily_clear": "Daily quest cleared", "milestone": "Milestone reached",
              "goal": "Main quest completed", "skill_advance": "Skill advanced"}
    return XPAward(amount, f"{kind}:{ref}", ((labels[kind], f"+{amount}"),))


@dataclass(frozen=True)
class LedgerEntry:
    idempotency_key: str
    amount: int
    attribute: AttributeKey | None   # None = Player-only bonus (e.g. daily clear)
    occurred_at: datetime
    reason: str


@dataclass
class Ledger:
    """Reference implementation of the append-only XP ledger semantics.

    The database enforces the same rule with UNIQUE(player_id, idempotency_key).
    """

    entries: list[LedgerEntry] = field(default_factory=list)

    def record(self, entry: LedgerEntry) -> LedgerEntry:
        if entry.amount < 0:
            raise ValidationFailed("XP awards can't be negative.")
        if any(e.idempotency_key == entry.idempotency_key for e in self.entries):
            raise DuplicateAward("This reward was already granted.", key=entry.idempotency_key)
        self.entries.append(entry)
        return entry

    def total(self, attribute: AttributeKey | None = None) -> int:
        if attribute is None:
            return sum(e.amount for e in self.entries)
        return sum(e.amount for e in self.entries if e.attribute == attribute)

    def earned_on(self, day_start_utc: datetime, day_end_utc: datetime) -> int:
        return sum(e.amount for e in self.entries if day_start_utc <= e.occurred_at < day_end_utc)


# ---------------------------------------------------------------- skills


@dataclass(frozen=True)
class Evidence:
    id: str
    skill_id: str
    kind: EvidenceKind
    occurred_at: datetime
    local_date: date
    outcome: QuestOutcome | None = None
    difficulty: int | None = None
    help: HelpLevel | None = None
    verified: bool = True


@dataclass(frozen=True)
class RuleProgress:
    target: SkillState
    have: int
    need: int
    description: str

    @property
    def fraction(self) -> float:
        return min(1.0, self.have / self.need) if self.need else 1.0


@dataclass(frozen=True)
class SkillEvaluation:
    state: SkillState
    previous: SkillState
    next_rule: RuleProgress | None

    @property
    def advanced(self) -> bool:
        return self.state > self.previous


_ATTEMPT_KINDS = frozenset({EvidenceKind.QUEST, EvidenceKind.MEASUREMENT, EvidenceKind.REFLECTION, EvidenceKind.PATTERN})


def _qualifies(e: Evidence, rule: SkillRule) -> bool:
    if not e.verified or e.outcome != QuestOutcome.CLEARED:
        return False
    if (e.difficulty or 1) < rule.min_difficulty:
        return False
    help_rank = _HELP_RANK[e.help] if e.help is not None else 0
    return help_rank <= rule.max_help


def describe_rule(rule: SkillRule) -> str:
    if rule.proofs or rule.trials:
        parts = []
        if rule.proofs:
            parts.append(f"{rule.proofs} real-stakes proof{'s' if rule.proofs > 1 else ''}")
        if rule.trials:
            parts.append(f"{rule.trials} cleared trial{'s' if rule.trials > 1 else ''}")
        return " and ".join(parts)
    help_txt = {0: " on your own", 1: " with at most a hint", 2: ""}[rule.max_help]
    diff_txt = f" at difficulty {rule.min_difficulty}+" if rule.min_difficulty > 1 else ""
    scope = f" of your last {rule.last_n_attempts} attempts" if rule.last_n_attempts else f" in {rule.within_days} days"
    days = f", on {rule.distinct_days}+ different days" if rule.distinct_days > 1 else ""
    return f"{rule.required} cleared{diff_txt}{help_txt}{scope}{days}"


def _rule_progress(rule: SkillRule, evidence: list[Evidence], now: datetime) -> tuple[bool, RuleProgress]:
    proofs = sum(1 for e in evidence if e.kind == EvidenceKind.PROOF and e.verified)
    trials = sum(1 for e in evidence if e.kind == EvidenceKind.TRIAL and e.verified)
    if rule.proofs or rule.trials:
        have = min(proofs, rule.proofs) + min(trials, rule.trials)
        need = rule.proofs + rule.trials
        ok = proofs >= rule.proofs and trials >= rule.trials
        return ok, RuleProgress(rule.target, have, need, describe_rule(rule))
    cutoff = now - timedelta(days=rule.within_days)
    attempts = sorted((e for e in evidence if e.kind in _ATTEMPT_KINDS and e.occurred_at >= cutoff),
                      key=lambda e: e.occurred_at, reverse=True)
    if rule.last_n_attempts:
        attempts = attempts[: rule.last_n_attempts]
    qualifying = [e for e in attempts if _qualifies(e, rule)]
    days = len({e.local_date for e in qualifying})
    ok = len(qualifying) >= rule.required and days >= rule.distinct_days
    return ok, RuleProgress(rule.target, min(len(qualifying), rule.required), rule.required, describe_rule(rule))


def evaluate_skill_state(current: SkillState, evidence: Iterable[Evidence], now: datetime,
                         cfg: ProgressionConfig, rules: tuple[SkillRule, ...] | None = None) -> SkillEvaluation:
    """Advance a skill as far as its evidence allows. States never decay."""
    if now.tzinfo is None:
        raise ValidationFailed("now must be timezone-aware")
    ev = list(evidence)
    ordered = sorted(rules or cfg.skill_rules, key=lambda r: r.target)
    state = current
    next_progress: RuleProgress | None = None
    for rule in ordered:
        if rule.target <= state:
            continue
        if rule.target != state + 1:
            break
        ok, progress = _rule_progress(rule, ev, now)
        if ok:
            state = rule.target
            continue
        next_progress = progress
        break
    return SkillEvaluation(state, current, next_progress)


def development_score(verified_states: Iterable[SkillState], catalogue_size: int) -> int:
    """0..100. Mean of the best `catalogue_size` verified states ÷ MASTERED.

    Undiscovered skills contribute 0; extra custom skills can only replace a lower
    state in the top K, so adding or awakening a skill never lowers the score.
    """
    if catalogue_size <= 0:
        return 0
    top = sorted((int(s) for s in verified_states), reverse=True)[:catalogue_size]
    top += [0] * (catalogue_size - len(top))
    return round(100 * sum(top) / (catalogue_size * int(SkillState.MASTERED)))


# ---------------------------------------------------------------- rank


@dataclass(frozen=True)
class RankStatus:
    rank: Rank
    next_rank: Rank | None
    requirements: tuple[tuple[str, int, int], ...]  # (label, have, need) for the next rank


def compute_rank(trials_by_attribute: dict[AttributeKey, int], proofs: int, cfg: ProgressionConfig) -> RankStatus:
    total_trials = sum(trials_by_attribute.values())
    attrs_with_trial = sum(1 for v in trials_by_attribute.values() if v > 0)
    current = Rank.E
    for name, trials, attrs, need_proofs in cfg.rank_requirements:
        if total_trials >= trials and attrs_with_trial >= attrs and proofs >= need_proofs:
            current = Rank(name)
        else:
            break
    idx = RANK_ORDER.index(current)
    if idx + 1 >= len(RANK_ORDER):
        return RankStatus(current, None, ())
    nxt = RANK_ORDER[idx + 1]
    req = next(r for r in cfg.rank_requirements if r[0] == nxt.value)
    return RankStatus(current, nxt, (
        ("Trials cleared", total_trials, req[1]),
        ("Attributes with a cleared trial", attrs_with_trial, req[2]),
        ("Real-stakes proofs", proofs, req[3]),
    ))


# ---------------------------------------------------------------- achievements


@dataclass(frozen=True)
class PlayerStats:
    quests_cleared: int = 0
    daily_clears: int = 0
    active_days_last_7: int = 0
    skills_capable_or_above: int = 0
    attributes_with_evidence_last_7: int = 0
    returns_after_break: int = 0
    trials_cleared: int = 0
    goals_completed: int = 0
    honest_not_cleared: int = 0


@dataclass(frozen=True)
class AchievementDef:
    code: str
    title: str
    description: str
    attribute: AttributeKey | None
    test: Callable[[PlayerStats], bool]


ACHIEVEMENTS: tuple[AchievementDef, ...] = (
    AchievementDef("first_quest", "First Step", "Clear your first quest", None, lambda s: s.quests_cleared >= 1),
    AchievementDef("first_daily_clear", "First Light", "Clear every core quest in a day", None, lambda s: s.daily_clears >= 1),
    AchievementDef("week_active", "Seven Suns", "Be active on 7 of the last 7 days", AttributeKey.CHARACTER,
                   lambda s: s.active_days_last_7 >= 7),
    AchievementDef("first_capable", "Proof of Skill", "Reach Capable in any skill", None, lambda s: s.skills_capable_or_above >= 1),
    AchievementDef("complete_human_week", "Complete Human", "Record evidence in all six attributes within a week", None,
                   lambda s: s.attributes_with_evidence_last_7 >= 6),
    AchievementDef("unbroken", "Unbroken", "Come back after a break, three times", AttributeKey.CHARACTER,
                   lambda s: s.returns_after_break >= 3),
    AchievementDef("first_trial", "Trial Walker", "Clear your first rank trial", None, lambda s: s.trials_cleared >= 1),
    AchievementDef("first_goal", "Main Quest Complete", "Complete a main quest", None, lambda s: s.goals_completed >= 1),
    AchievementDef("honest_ledger", "Honest Ledger", "Record five quests you didn't clear, honestly", AttributeKey.CHARACTER,
                   lambda s: s.honest_not_cleared >= 5),
    AchievementDef("quests_25", "Steady Hand", "Clear 25 quests", None, lambda s: s.quests_cleared >= 25),
)


def new_achievements(stats: PlayerStats, already: set[str]) -> list[AchievementDef]:
    return [a for a in ACHIEVEMENTS if a.code not in already and a.test(stats)]


# ---------------------------------------------------------------- Character pattern evidence


@dataclass(frozen=True)
class DayActivity:
    local_date: date
    core_planned: int = 0
    core_cleared: int = 0
    quests_recorded: int = 0       # debriefs submitted (any outcome)
    honest_not_cleared: int = 0    # debriefs recorded as not cleared

    @property
    def active(self) -> bool:
        return self.quests_recorded > 0


@dataclass(frozen=True)
class PatternEvidence:
    skill_key: str           # character skill slug
    local_date: date
    difficulty: int
    note: str

    @property
    def idempotency_key(self) -> str:
        return f"pattern:{self.skill_key}:{self.local_date.isoformat()}"


def character_patterns(history: list[DayActivity], day: date, gap_days: int = 2) -> list[PatternEvidence]:
    """Pattern evidence for `day`, derived from behaviour, never from quest content.

    Recorded at most once per skill per day (idempotency key), so it can't double-count.
    """
    by_day = {d.local_date: d for d in history}
    today = by_day.get(day)
    if today is None or not today.active:
        return []
    out: list[PatternEvidence] = []
    if today.core_planned > 0 and today.core_cleared >= today.core_planned:
        out.append(PatternEvidence("discipline", day, 3 if today.core_planned >= 2 else 2,
                                   f"Cleared all {today.core_planned} core quests"))
    if today.honest_not_cleared > 0:
        out.append(PatternEvidence("accountability", day, 2, "Recorded a quest you didn't clear, honestly"))
    previous_active = max((d.local_date for d in history if d.local_date < day and d.active), default=None)
    if previous_active is not None and (day - previous_active).days > gap_days:
        out.append(PatternEvidence("resilience", day, 3,
                                   f"Came back after {(day - previous_active).days - 1} days away"))
    return out


def attribute_order() -> tuple[AttributeKey, ...]:
    return ATTRIBUTE_ORDER


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
