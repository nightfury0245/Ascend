"""Request schemas. Responses are plain JSON documented in docs/API_DOCUMENTATION.md."""
from __future__ import annotations

from datetime import date, datetime, time
from uuid import UUID
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.domain import activation as act

Attr = Literal["body", "mind", "money", "relationships", "work", "learning"]
Prio = Literal["focus", "grow", "maintain", "dormant"]
GoalPrio = Literal["low", "medium", "high", "critical"]
Kind = Literal["main", "daily", "side", "challenge", "exploration"]
BlockCat = Literal["sleep", "work", "exercise", "relationship", "leisure", "other"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ActionPlanIn(Strict):
    revision: UUID | None = None
    quest_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    cue_key: Literal["open_quest", "after_breakfast", "after_work", "custom"]
    cue_text: str = Field(default="", max_length=120)
    rehearsed: bool = False


class DeviceIn(Strict):
    kind: Literal["web", "ios", "wall"] = "web"
    name: str = Field("Browser", max_length=80)


class SetupIn(Strict):
    email: EmailStr
    password: str = Field(min_length=8, max_length=200)
    display_name: str = Field(min_length=1, max_length=80)
    timezone: str = Field("Asia/Kolkata", max_length=64)
    device: DeviceIn = DeviceIn()
    invite_code: str | None = Field(None, max_length=40)
    privacy_version: str | None = Field(None, max_length=20)


class ResetIn(Strict):
    email: EmailStr
    code: str = Field(min_length=1, max_length=40)
    new_password: str = Field(min_length=8, max_length=200)


class FeedbackIn(Strict):
    kind: Literal["problem", "idea", "liked"]
    screen: str = Field(max_length=24, pattern=r"^[a-z]+$")
    note: str = Field(min_length=1, max_length=2000)


class LoginIn(Strict):
    email: EmailStr
    password: str = Field(max_length=200)
    device: DeviceIn = DeviceIn()


class RefreshIn(Strict):
    refresh_token: str | None = None


class NorthStarIn(Strict):
    statement: str = Field("", max_length=500)           # empty: none yet, which is fine
    values: list[str] | None = Field(None, max_length=3)
    aspiration: str | None = Field(None, max_length=1000)


class CapacityIn(Strict):
    weekday_minutes: int = Field(ge=0, le=600)
    weekend_minutes: int = Field(ge=0, le=900)
    wake_time: time
    sleep_time: time
    preferred_window: Literal["morning", "evening", "any"] = "evening"


class BlockIn(Strict):
    label: str = Field(min_length=1, max_length=40)
    category: BlockCat
    start_time: time
    end_time: time
    days_of_week: list[int] = Field(default_factory=lambda: [0, 1, 2, 3, 4, 5, 6])
    active: bool = True


class BlockPatch(Strict):
    label: str | None = Field(None, max_length=40)
    category: BlockCat | None = None
    start_time: time | None = None
    end_time: time | None = None
    days_of_week: list[int] | None = None
    active: bool | None = None


class AreaIn(Strict):
    attribute: Attr
    skill_key: str
    claimed_state: int | None = Field(None, ge=0, le=6)


class GoalIn(Strict):
    title: str = Field(min_length=1, max_length=160)
    attribute: Attr
    skill_key: str | None = None
    skill_id: str | None = None
    description: str | None = Field(None, max_length=4000)
    why: str | None = Field(None, max_length=1000)
    serves_value: str | None = Field(None, max_length=40)
    also_builds: list[Attr] = []
    priority: GoalPrio = "medium"
    status: Literal["draft", "active", "dormant"] = "active"
    target_date: date | None = None
    milestones: list[str] = Field(default_factory=list, max_length=20)
    milestone_minutes: list[int | None] = Field(default_factory=list, max_length=20)
    has_finish: bool = True
    specialisations: list[str] = Field(default_factory=list, max_length=12)


class OnboardingIn(Strict):
    display_name: str = Field(min_length=1, max_length=80)
    timezone: str = Field(max_length=64)
    north_star: NorthStarIn | None = None
    priorities: dict[Attr, Prio]
    capacity: CapacityIn
    protected_blocks: list[BlockIn] = Field(default_factory=list, max_length=20)
    development_areas: list[AreaIn] = Field(default_factory=list, max_length=40)
    goals: list[GoalIn] = Field(default_factory=list, max_length=6)


class ProfilePatch(Strict):
    display_name: str | None = Field(None, max_length=80)
    timezone: str | None = Field(None, max_length=64)
    title: str | None = Field(None, max_length=80)
    planner_uses_profile: bool | None = None       # Settings: the AI Director may use approved profile answers
    shape_quests: bool | None = None       # small quests that lead back to a Strong lane
    quiet_lines: bool | None = None        # the one line after a quest, and notes in a recap
    mind_ai: bool | None = None            # Mind answers may go to Strata when a quest is built
    planning_notice_seen: Literal[True] | None = None   # dismiss the one-time planning-data notice


class PasswordChange(Strict):
    current_password: str
    new_password: str = Field(min_length=8, max_length=200)


class DeleteAccount(Strict):
    password: str


class PriorityIn(Strict):
    priority: Prio


class SkillIn(Strict):
    attribute: Attr
    name: str = Field(min_length=2, max_length=60)
    parent_id: str | None = None


class SkillPatch(Strict):
    name: str | None = Field(None, max_length=60)
    awakened: bool | None = None
    archived: bool | None = None
    private: bool | None = None
    claimed_state: int | None = Field(None, ge=0, le=6)


class EvidenceIn(Strict):
    kind: Literal["measurement", "reflection", "proof"]
    note: str = Field(min_length=3, max_length=2000)
    outcome: Literal["cleared", "partial", "not_cleared"] = "cleared"
    difficulty: int = Field(2, ge=1, le=5)


class GoalPatch(Strict):
    title: str | None = Field(None, max_length=160)
    description: str | None = Field(None, max_length=4000)
    why: str | None = Field(None, max_length=1000)
    serves_value: str | None = Field(None, max_length=40)
    priority: GoalPrio | None = None
    target_date: date | None = None
    clear_target_date: bool = False
    also_builds: list[Attr] | None = None
    has_finish: bool | None = None


class PathIn(Strict):
    on_path: bool | None = None
    pace: Literal["lighter", "yours", "more"] | None = None
    has_finish: bool | None = None


class LaneMoveIn(Strict):
    skill_id: UUID
    to: Attr


class LaneSuggestIn(Strict):
    title: str = Field(min_length=1, max_length=160)
    kind: Literal["skill", "quest"] = "quest"


class WhenIn(Strict):
    when: Literal["today", "library", "date"]
    day: date | None = None


class SpotlightIn(Strict):
    choice: Literal["focus", "enjoying", "both"]


class GoalStatusIn(Strict):
    status: Literal["draft", "active", "dormant", "completed", "archived", "abandoned"]


class OrderIn(Strict):
    ids: list[str]


class MilestoneIn(Strict):
    title: str = Field(min_length=1, max_length=160)
    estimated_minutes: int | None = Field(None, ge=5, le=60000)


class MilestonePatch(Strict):
    title: str | None = Field(None, max_length=160)
    done: bool | None = None
    estimated_minutes: int | None = Field(None, ge=5, le=60000)


class QuestIn(Strict):
    kind: Kind = "daily"
    title: str = Field(min_length=1, max_length=160)
    description: str | None = Field(None, max_length=4000)
    expected_outcome: str | None = Field(None, max_length=1000)
    completion_criteria: list[str] = Field(default_factory=list, max_length=10)
    attribute: Attr
    skill_id: str | None = None
    goal_id: str | None = None
    milestone_id: str | None = None
    difficulty: int | None = Field(None, ge=1, le=5)
    estimated_minutes: int = Field(ge=1, le=720)
    minimum_minutes: int | None = Field(None, ge=1, le=720)
    priority: GoalPrio = "medium"
    scheduled_date: date | None = None
    deadline: date | None = None
    host_category: Literal["exercise", "relationship", "leisure"] | None = None
    touches: Attr | None = None
    in_library: bool = False
    is_trial: bool = False


class QuestPatch(Strict):
    kind: Kind | None = None
    title: str | None = Field(None, min_length=1, max_length=160)
    description: str | None = Field(None, max_length=4000)
    expected_outcome: str | None = Field(None, max_length=1000)
    completion_criteria: list[str] | None = Field(None, max_length=10)
    skill_id: str | None = None
    goal_id: str | None = None
    milestone_id: str | None = None
    difficulty: int | None = Field(None, ge=1, le=5)
    estimated_minutes: int | None = Field(None, ge=1, le=720)
    minimum_minutes: int | None = Field(None, ge=1, le=720)
    priority: GoalPrio | None = None
    deadline: date | None = None
    clear_deadline: bool = False
    host_category: Literal["exercise", "relationship", "leisure"] | None = None
    touches: Attr | None = None


class SkipIn(Strict):
    reason: str = Field(min_length=1, max_length=200)


class RescheduleIn(Strict):
    date: date
    confirm: bool = False


class CancelIn(Strict):
    reason: str | None = Field(None, max_length=200)


class CompleteIn(Strict):
    outcome: Literal["cleared", "partial", "not_cleared"]
    actual_minutes: int = Field(ge=0, le=720)
    feel: Literal["too_easy", "right", "too_hard"]
    engagement: int = Field(ge=1, le=5)
    feel_explicit: bool = False
    engagement_explicit: bool = False
    help: Literal["none", "hint", "solution"] | None = None
    blockers: list[Literal["too_difficult", "not_enough_time", "estimate_off", "low_energy", "interrupted",
                           "missing_prerequisite", "lost_interest", "external_event"]] = Field(default_factory=list, max_length=8)
    learning: str | None = Field(None, max_length=2000)
    reflection: str | None = Field(None, max_length=2000)


class SupportIn(Strict):
    trigger: Literal["entry", "stuck", "smaller"] = "entry"
    # This is an explicit current-session budget, never a claim about sensed attention.
    available_minutes: int = Field(ge=0, le=240, strict=True)
    budget_source: Literal["user_input", "quest_estimate"] = "user_input"


class CheckinIn(Strict):
    energy: Literal["low", "medium", "high"]
    focus_minutes: int | None = Field(None, ge=0, le=600)
    mode: Literal["minimum", "rest"] | None = None
    note: str | None = Field(None, max_length=1000)


class BreakIn(Strict):
    days: Literal[3, 7, 14, 28] | None      # null: until I'm back


class TomorrowIn(Strict):
    ref: str = Field(min_length=1, max_length=80)


class ReflectionIn(Strict):
    wins: str | None = Field(None, max_length=2000)
    challenges: str | None = Field(None, max_length=2000)
    insight: str | None = Field(None, max_length=2000)


class AiGoalIn(Strict):
    text: str = Field(min_length=5, max_length=1000)
    attribute_hint: Attr | None = None


class InteractionIn(Strict):
    """One named product interaction (DATA-UX-001). No free text: every field is an id or an allow-listed code."""
    event_id: UUID
    session_id: UUID
    sequence: int = Field(ge=0, le=1_000_000)
    occurred_at: datetime
    event_name: Literal[tuple(act.EVENTS)]  # type: ignore[valid-type]
    screen_id: Literal[act.SCREENS]  # type: ignore[valid-type]
    cta_id: Literal[act.CTAS] | None = None  # type: ignore[valid-type]
    result: Literal[act.RESULTS]  # type: ignore[valid-type]
    reason_code: Literal[act.REASONS] | None = None  # type: ignore[valid-type]
    subject_type: Literal["quest", "goal"] | None = None
    subject_id: UUID | None = None
    context: dict[str, str] = Field(default_factory=dict, max_length=6)


class MissionIn(Strict):
    lane: Attr
    event: InteractionIn


class ScanDraftIn(Strict):
    """The whole draft; field values are checked against the versioned scan catalogue in the service."""
    revision: int = Field(ge=0)
    data: dict = Field(default_factory=dict)


class ScanCvIn(Strict):
    """A CV for the Career route, read once on the server. Only its derived skill list is kept."""
    filename: str = Field(min_length=1, max_length=200)
    content_base64: str = Field(min_length=4, max_length=13_400_000)   # 10 MB of file as base64


class ScanEdit(Strict):
    index: int = Field(ge=0, le=1)
    title: str | None = Field(None, min_length=3, max_length=160)
    minutes: int | None = Field(None, ge=2, le=30)


class ScanAcceptIn(Strict):
    proposal_id: str = Field(max_length=40)
    goal_title: str | None = Field(None, min_length=3, max_length=160)
    edits: list[ScanEdit] = Field(default_factory=list, max_length=2)
    drop: list[int] = Field(default_factory=list, max_length=1)
    money: bool = False
    health: bool = False
