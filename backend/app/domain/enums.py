"""Shared enumerations for the Player System domain.

Values are lowercase strings so they serialise directly into JSON and database
enums without translation tables. Order matters only where IntEnum is used.
"""
from __future__ import annotations

from enum import Enum, IntEnum


class AttributeKey(str, Enum):
    """Six fixed lanes (lanes-v2). Code and API keep the name "attribute"; players see "lane"."""

    BODY = "body"
    MIND = "mind"
    MONEY = "money"
    RELATIONSHIPS = "relationships"
    WORK = "work"
    LEARNING = "learning"


# Clockwise order on the life chart, starting at the top. The one source of truth for lanes.
ATTRIBUTE_ORDER: tuple[AttributeKey, ...] = (
    AttributeKey.BODY,
    AttributeKey.MIND,
    AttributeKey.MONEY,
    AttributeKey.RELATIONSHIPS,
    AttributeKey.WORK,
    AttributeKey.LEARNING,
)
LANES: tuple[str, ...] = tuple(a.value for a in ATTRIBUTE_ORDER)

# Read-only map for history recorded before migration 0014 (snapshots, telemetry context).
LEGACY_LANE_MAP: dict[str, str] = {"career": "work", "workout": "body", "health": "body",
                                   "money": "money", "relationships": "relationships"}


def current_lane(key: str) -> str:
    """A lane key as stored today, whichever version wrote it."""
    return LEGACY_LANE_MAP.get(key, key)


class Priority(str, Enum):
    """How strongly the Player wants to focus on a lane. Stored names are older than the names players see.
    There is no limit on how many lanes can be Strong: time is the limit, and strength shares it out."""

    FOCUS = "focus"        # Strong: the biggest share of the week
    GROW = "grow"          # Steady: a middle share
    MAINTAIN = "maintain"  # Light: a small share; anything done there counts
    DORMANT = "dormant"    # Resting: no quests, and everything built stays


STRENGTH: dict[str, str] = {"focus": "Strong", "grow": "Steady", "maintain": "Light", "dormant": "Resting"}
PRIORITY_ORDER: tuple[str, ...] = ("dormant", "maintain", "grow", "focus")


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
    PATTERN = "pattern"          # legacy: Character behaviour evidence, removed with Core Lanes V1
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
