"""Shared enumerations for the Player System domain.

Values are lowercase strings so they serialise directly into JSON and database
enums without translation tables. Order matters only where IntEnum is used.
"""
from __future__ import annotations

from enum import Enum, IntEnum


class AttributeKey(str, Enum):
    HEALTH = "health"
    WEALTH = "wealth"
    WISDOM = "wisdom"
    CONNECTION = "connection"
    CHARACTER = "character"
    CONTRIBUTION = "contribution"


# Clockwise radar order, fixed by the product specification.
ATTRIBUTE_ORDER: tuple[AttributeKey, ...] = (
    AttributeKey.HEALTH,
    AttributeKey.WEALTH,
    AttributeKey.WISDOM,
    AttributeKey.CONNECTION,
    AttributeKey.CHARACTER,
    AttributeKey.CONTRIBUTION,
)


class Priority(str, Enum):
    """How much of the Player's attention an attribute should receive."""

    FOCUS = "focus"        # most quest time; at most MAX_FOCUS attributes
    GROW = "grow"          # steady quests most weeks
    MAINTAIN = "maintain"  # light touch; nudged when quiet
    DORMANT = "dormant"    # no quests, no nudges, progress kept


MAX_FOCUS_ATTRIBUTES = 2


class SkillState(IntEnum):
    """Generic capability ladder shared by every skill in every attribute."""

    UNDISCOVERED = 0
    AWARE = 1
    LEARNING = 2
    PRACTICING = 3
    CAPABLE = 4
    PROVEN = 5
    MASTERED = 6


class QuestKind(str, Enum):
    MAIN = "main"                # milestone-scale quest tied to a goal; may span days
    DAILY = "daily"              # core quest of a day; counts toward the daily clear
    SIDE = "side"                # optional; never counts against the Player
    CHALLENGE = "challenge"      # harder transfer test; optional
    EXPLORATION = "exploration"  # novelty; sealed until the daily clear


class QuestStatus(str, Enum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    PAUSED = "paused"
    DONE = "done"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"
    EXPIRED = "expired"  # released at day rollover; never becomes backlog


class QuestOutcome(str, Enum):
    CLEARED = "cleared"
    PARTIAL = "partial"
    NOT_CLEARED = "not_cleared"


class HelpLevel(str, Enum):
    NONE = "none"
    HINT = "hint"
    SOLUTION = "solution"


class Feel(str, Enum):
    TOO_EASY = "too_easy"
    RIGHT = "right"
    TOO_HARD = "too_hard"


class Blocker(str, Enum):
    TOO_DIFFICULT = "too_difficult"
    NOT_ENOUGH_TIME = "not_enough_time"
    ESTIMATE_OFF = "estimate_off"
    LOW_ENERGY = "low_energy"
    INTERRUPTED = "interrupted"
    MISSING_PREREQUISITE = "missing_prerequisite"
    LOST_INTEREST = "lost_interest"
    EXTERNAL_EVENT = "external_event"


class Energy(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class GoalStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    DORMANT = "dormant"   # parked: visible, issues no quests
    COMPLETED = "completed"
    ARCHIVED = "archived"
    ABANDONED = "abandoned"


class GoalPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EvidenceKind(str, Enum):
    QUEST = "quest"              # produced by a debriefed quest
    MEASUREMENT = "measurement"  # a measured result, e.g. a 5K time
    REFLECTION = "reflection"    # written reflection credited to one skill
    PATTERN = "pattern"          # behaviour over time (Character); computed, once per period
    PROOF = "proof"              # real-stakes demonstration (interview, race, shipped work)
    TRIAL = "trial"              # cleared rank trial


class BlockCategory(str, Enum):
    SLEEP = "sleep"
    WORK = "work"
    EXERCISE = "exercise"
    RELATIONSHIP = "relationship"
    LEISURE = "leisure"
    OTHER = "other"


class PlanMode(str, Enum):
    NORMAL = "normal"
    LOW_ENERGY = "low_energy"
    MINIMUM = "minimum"
    RECOVERY = "recovery"
    REST = "rest"


class PlanRole(str, Enum):
    CORE = "core"
    OPTIONAL = "optional"
    EXPLORATION = "exploration"
    MINIMUM_OPTION = "minimum_option"


class Rank(str, Enum):
    E = "E"
    D = "D"
    C = "C"
    B = "B"
    A = "A"
    S = "S"


RANK_ORDER: tuple[Rank, ...] = (Rank.E, Rank.D, Rank.C, Rank.B, Rank.A, Rank.S)
