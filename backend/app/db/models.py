"""SQLAlchemy 2.0 models. See docs/DATABASE_SCHEMA.md.

Integrity rules live in the database: unique XP idempotency keys, single-credit
evidence, CHECK constraints for every enum and range, cascade delete from players.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, time

from sqlalchemy import (BigInteger, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, Numeric,
                        SmallInteger, String, Text, Time, UniqueConstraint, func, text)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.domain.enums import LANES
from app.domain.activation import ALL_STAGES, CTAS, EVENT_CLASSES, EVENTS, REASONS, RESULTS, SCREENS, SUBJECTS


class Base(DeclarativeBase):
    pass


def _enum(col: str, values: list[str]) -> CheckConstraint:
    joined = ",".join(f"'{v}'" for v in values)
    return CheckConstraint(f"{col} IN ({joined})", name=f"ck_{col}")


ATTRS = list(LANES)
PK = lambda: mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)  # noqa: E731
CREATED = lambda: mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)  # noqa: E731
UPDATED = lambda: mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)  # noqa: E731


def player_fk() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), nullable=False, index=True)


# ---------------------------------------------------------------- identity

class Player(Base):
    __tablename__ = "players"
    id: Mapped[uuid.UUID] = PK()
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(80), nullable=False, server_default="Newly awakened")
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    recovery_until: Mapped[date | None] = mapped_column(Date)
    last_rollover_date: Mapped[date | None] = mapped_column(Date)
    capacity_delta_date: Mapped[date | None] = mapped_column(Date)
    capacity_delta_minutes: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    # Act I first-session journey (app/domain/activation.py)
    activation_stage: Mapped[str] = mapped_column(String(24), nullable=False, server_default="initialized")
    activation_quest_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("quests.id", ondelete="SET NULL", use_alter=True))
    # Planning data: approved profile answers feed the AI Director unless the player turns it off in Settings.
    # The one-time notice is account-level; sensitive sources (CV, health) still get their own notice where supplied.
    planner_uses_profile: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    planning_notice_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Six lanes (0014): set for accounts that never need the "Your lanes grew" screen, or once it was seen
    lanes_upgrade_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # 0015: the Player's own switches
    shape_quests: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))   # easy-start quests
    quiet_lines: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))    # whispers and kept moments
    mind_ai: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))       # AI may read Mind notes
    north_star_later: Mapped[date | None] = mapped_column(Date)            # "Not yet": drafts wait until this day
    north_star_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = CREATED()
    updated_at: Mapped[datetime] = UPDATED()
    __table_args__ = (_enum("activation_stage", list(ALL_STAGES)),)


class Device(Base):
    __tablename__ = "devices"
    __table_args__ = (_enum("kind", ["web", "ios", "wall"]), _enum("scope", ["full", "display"]))
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    kind: Mapped[str] = mapped_column(String(8), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    scope: Mapped[str] = mapped_column(String(8), nullable=False, server_default="full")
    created_at: Mapped[datetime] = CREATED()
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuthSession(Base):
    __tablename__ = "sessions"
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    device_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    refresh_token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    previous_token_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = CREATED()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    rotated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    user_agent: Mapped[str | None] = mapped_column(String(200))


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    response: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = CREATED()


# ---------------------------------------------------------------- purpose, priorities, capacity

class NorthStar(Base):
    __tablename__ = "north_star"
    __table_args__ = (CheckConstraint("cardinality(\"values\") BETWEEN 0 AND 3", name="ck_values_count"),)
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    values: Mapped[list[str]] = mapped_column(ARRAY(String(40)), nullable=False)
    aspiration: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = UPDATED()


class AttributeSetting(Base):
    __tablename__ = "attribute_settings"
    __table_args__ = (_enum("attribute", ATTRS), _enum("priority", ["focus", "grow", "maintain", "dormant"]))
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    attribute: Mapped[str] = mapped_column(String(16), primary_key=True)
    priority: Mapped[str] = mapped_column(String(10), nullable=False)
    updated_at: Mapped[datetime] = UPDATED()


class Capacity(Base):
    __tablename__ = "capacity"
    __table_args__ = (CheckConstraint("weekday_minutes BETWEEN 0 AND 600", name="ck_weekday"),
                      CheckConstraint("weekend_minutes BETWEEN 0 AND 900", name="ck_weekend"),
                      _enum("preferred_window", ["morning", "evening", "any"]))
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    weekday_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    weekend_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    wake_time: Mapped[time] = mapped_column(Time, nullable=False)
    sleep_time: Mapped[time] = mapped_column(Time, nullable=False)
    preferred_window: Mapped[str] = mapped_column(String(8), nullable=False, server_default="evening")


class ProtectedBlock(Base):
    __tablename__ = "protected_blocks"
    __table_args__ = (_enum("category", ["sleep", "work", "exercise", "relationship", "leisure", "other"]),)
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    label: Mapped[str] = mapped_column(String(40), nullable=False)
    category: Mapped[str] = mapped_column(String(14), nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    days_of_week: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger), nullable=False, server_default="{0,1,2,3,4,5,6}")
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    created_at: Mapped[datetime] = CREATED()


class DailyCheckin(Base):
    __tablename__ = "daily_checkins"
    __table_args__ = (_enum("energy", ["low", "medium", "high"]),)
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    local_date: Mapped[date] = mapped_column(Date, primary_key=True)
    energy: Mapped[str] = mapped_column(String(8), nullable=False)
    focus_minutes: Mapped[int | None] = mapped_column(Integer)
    requested_mode: Mapped[str | None] = mapped_column(String(12))
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = CREATED()


# ---------------------------------------------------------------- skills & evidence

class Skill(Base):
    __tablename__ = "skills"
    __table_args__ = (UniqueConstraint("player_id", "attribute", "key"), _enum("attribute", ATTRS),
                      CheckConstraint("verified_state BETWEEN 0 AND 6", name="ck_verified"),
                      CheckConstraint("claimed_state IS NULL OR claimed_state BETWEEN 0 AND 6", name="ck_claimed"),
                      CheckConstraint("current_difficulty BETWEEN 1 AND 5", name="ck_difficulty"))
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    attribute: Mapped[str] = mapped_column(String(16), nullable=False)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"))
    key: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    is_custom: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    is_private: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    is_sensitive: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    pattern_only: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    awakened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_state: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    claimed_state: Mapped[int | None] = mapped_column(SmallInteger)
    current_difficulty: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="2")
    estimate_ratio: Mapped[float | None] = mapped_column(Numeric(5, 3, asdecimal=False))
    estimate_samples: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    origin_attribute: Mapped[str | None] = mapped_column(String(16))     # five-lane value, for the export and the downgrade
    origin_key: Mapped[str | None] = mapped_column(String(60))
    created_at: Mapped[datetime] = CREATED()
    updated_at: Mapped[datetime] = UPDATED()


class Evidence(Base):
    __tablename__ = "evidence"
    __table_args__ = (UniqueConstraint("player_id", "idempotency_key"),
                      _enum("kind", ["quest", "measurement", "reflection", "pattern", "proof", "trial"]),
                      Index("ix_evidence_skill_time", "skill_id", "occurred_at"))
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    skill_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(12), nullable=False)
    quest_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("quests.id", ondelete="SET NULL"), unique=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    local_date: Mapped[date] = mapped_column(Date, nullable=False)
    outcome: Mapped[str | None] = mapped_column(String(12))
    difficulty: Mapped[int | None] = mapped_column(SmallInteger)
    help: Mapped[str | None] = mapped_column(String(8))
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    note: Mapped[str | None] = mapped_column(Text)
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = CREATED()


class SkillStateHistory(Base):
    __tablename__ = "skill_state_history"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    player_id: Mapped[uuid.UUID] = player_fk()
    skill_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False)
    from_state: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    to_state: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)


# ---------------------------------------------------------------- goals & quests

class Goal(Base):
    __tablename__ = "goals"
    __table_args__ = (_enum("attribute", ATTRS),
                      _enum("status", ["draft", "active", "dormant", "completed", "archived", "abandoned"]),
                      _enum("priority", ["low", "medium", "high", "critical"]), _enum("pace", ["lighter", "yours", "more"]),
                      Index("uq_goal_on_path", "player_id", unique=True, postgresql_where=text("on_path")))
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    why: Mapped[str | None] = mapped_column(Text)
    serves_value: Mapped[str | None] = mapped_column(String(40))
    attribute: Mapped[str] = mapped_column(String(16), nullable=False)
    also_builds: Mapped[list[str]] = mapped_column(ARRAY(String(16)), nullable=False, server_default="{}")
    skill_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("skills.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default="active")
    priority: Mapped[str] = mapped_column(String(8), nullable=False, server_default="medium")
    target_date: Mapped[date | None] = mapped_column(Date)
    position: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = CREATED()
    updated_at: Mapped[datetime] = UPDATED()
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    origin_attribute: Mapped[str | None] = mapped_column(String(16))
    on_path: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))    # one goal per Player
    pace: Mapped[str] = mapped_column(String(8), nullable=False, server_default="yours")
    has_finish: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))  # "be calmer" has none, so no dates
    milestones: Mapped[list["Milestone"]] = relationship(order_by="Milestone.position", cascade="all, delete-orphan",
                                                         lazy="selectin")


class Milestone(Base):
    __tablename__ = "milestones"
    id: Mapped[uuid.UUID] = PK()
    goal_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("goals.id", ondelete="CASCADE"), nullable=False, index=True)
    player_id: Mapped[uuid.UUID] = player_fk()
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    estimated_minutes: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = CREATED()


QUEST_STATUSES = ["planned", "in_progress", "paused", "done", "skipped", "cancelled", "expired"]


class Quest(Base):
    __tablename__ = "quests"
    __table_args__ = (_enum("kind", ["main", "daily", "side", "challenge", "exploration"]), _enum("attribute", ATTRS),
                      _enum("status", QUEST_STATUSES), _enum("priority", ["low", "medium", "high", "critical"]),
                      _enum("source", ["user", "template", "system", "ai"]),
                      CheckConstraint("difficulty BETWEEN 1 AND 5", name="ck_difficulty"),
                      CheckConstraint("estimated_minutes > 0 AND estimated_minutes <= 720", name="ck_estimate"),
                      CheckConstraint("minimum_minutes > 0 AND minimum_minutes <= estimated_minutes", name="ck_minimum"),
                      CheckConstraint("outcome IS NULL OR outcome IN ('cleared','partial','not_cleared')", name="ck_outcome"),
                      CheckConstraint("xp_awarded >= 0", name="ck_xp"),
                      CheckConstraint("touches IS NULL OR (touches IN (%s) AND touches <> attribute)"
                                      % ",".join(f"'{a}'" for a in ATTRS), name="ck_touches"),
                      Index("ix_quests_player_status_date", "player_id", "status", "scheduled_date"))
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    kind: Mapped[str] = mapped_column(String(12), nullable=False)
    is_trial: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    expected_outcome: Mapped[str | None] = mapped_column(Text)
    completion_criteria: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    attribute: Mapped[str] = mapped_column(String(16), nullable=False)
    skill_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("skills.id", ondelete="SET NULL"))
    goal_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("goals.id", ondelete="SET NULL"), index=True)
    milestone_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("milestones.id", ondelete="SET NULL"))
    difficulty: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    minimum_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    priority: Mapped[str] = mapped_column(String(8), nullable=False, server_default="medium")
    status: Mapped[str] = mapped_column(String(12), nullable=False, server_default="planned")
    outcome: Mapped[str | None] = mapped_column(String(12))
    scheduled_date: Mapped[date | None] = mapped_column(Date)
    original_date: Mapped[date | None] = mapped_column(Date)
    reschedule_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    deadline: Mapped[date | None] = mapped_column(Date)
    host_category: Mapped[str | None] = mapped_column(String(14))
    source: Mapped[str] = mapped_column(String(10), nullable=False, server_default="user")
    template_key: Mapped[str | None] = mapped_column(String(60))
    touches: Mapped[str | None] = mapped_column(String(16))       # a second lane it helps; shown, never scored
    origin_attribute: Mapped[str | None] = mapped_column(String(16))
    in_library: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))   # waits until picked
    week_of: Mapped[date | None] = mapped_column(Date)            # Monday of the week a small lane was offered this quest
    return_path_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("return_paths.id", ondelete="SET NULL", use_alter=True))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    active_seconds: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    skip_reason: Mapped[str | None] = mapped_column(String(200))
    cancel_reason: Mapped[str | None] = mapped_column(String(200))
    xp_awarded: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = CREATED()
    updated_at: Mapped[datetime] = UPDATED()
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")


class QuestFeedback(Base):
    __tablename__ = "quest_feedback"
    __table_args__ = (CheckConstraint("actual_minutes BETWEEN 0 AND 720", name="ck_actual"),
                      CheckConstraint("engagement BETWEEN 1 AND 5", name="ck_engagement"),
                      _enum("feel", ["too_easy", "right", "too_hard"]))
    quest_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("quests.id", ondelete="CASCADE"), primary_key=True)
    player_id: Mapped[uuid.UUID] = player_fk()
    outcome: Mapped[str] = mapped_column(String(12), nullable=False)
    actual_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    feel: Mapped[str] = mapped_column(String(10), nullable=False)
    engagement: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    feel_explicit: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    engagement_explicit: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    help: Mapped[str | None] = mapped_column(String(8))
    blockers: Mapped[list[str]] = mapped_column(ARRAY(String(24)), nullable=False, server_default="{}")
    learning: Mapped[str | None] = mapped_column(Text)
    reflection: Mapped[str | None] = mapped_column(Text)
    local_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = CREATED()


# ---------------------------------------------------------------- plans & days

class DailyPlan(Base):
    __tablename__ = "daily_plans"
    __table_args__ = (UniqueConstraint("player_id", "local_date"),)
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    local_date: Mapped[date] = mapped_column(Date, nullable=False)
    mode: Mapped[str] = mapped_column(String(12), nullable=False)
    budget_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    focus_minutes_planned: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    deferred: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    items: Mapped[list["PlanItem"]] = relationship(order_by="PlanItem.position", cascade="all, delete-orphan",
                                                   lazy="selectin")


class PlanItem(Base):
    __tablename__ = "plan_items"
    id: Mapped[uuid.UUID] = PK()
    plan_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("daily_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    quest_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("quests.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    trimmed: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    protected_block_label: Mapped[str | None] = mapped_column(String(40))
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)


class DaySummary(Base):
    __tablename__ = "day_summaries"
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    local_date: Mapped[date] = mapped_column(Date, primary_key=True)
    core_planned: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    core_cleared: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    quests_recorded: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    honest_not_cleared: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    planned_minutes: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    xp: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    rest: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))   # a planned rest day


class Break(Base):
    """Time off the Player chose. Both dates are inclusive; no end date means "until I'm back"."""
    __tablename__ = "breaks"
    __table_args__ = (CheckConstraint("ends_on IS NULL OR ends_on >= starts_on", name="ck_break_dates"),)
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    ends_on: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = CREATED()


class TomorrowPin(Base):
    """The quest the Player kept for this day, the evening before."""
    __tablename__ = "tomorrow_pins"
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    local_date: Mapped[date] = mapped_column(Date, primary_key=True)
    quest_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("quests.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = CREATED()


class DailyReflection(Base):
    __tablename__ = "daily_reflections"
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    local_date: Mapped[date] = mapped_column(Date, primary_key=True)
    wins: Mapped[str | None] = mapped_column(Text)
    challenges: Mapped[str | None] = mapped_column(Text)
    insight: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = UPDATED()


# ---------------------------------------------------------------- progression

class XpLedger(Base):
    __tablename__ = "xp_ledger"
    __table_args__ = (UniqueConstraint("player_id", "idempotency_key", name="uq_xp_idempotency"),
                      # negative only for an auditable reversal of an earlier award (services/corrections.py)
                      CheckConstraint("amount >= 0 OR idempotency_key LIKE 'reversal:%'", name="ck_amount"),
                      Index("ix_xp_player_date", "player_id", "local_date"))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    player_id: Mapped[uuid.UUID] = player_fk()
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    attribute: Mapped[str | None] = mapped_column(String(16))
    quest_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("quests.id", ondelete="SET NULL"))
    skill_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("skills.id", ondelete="SET NULL"))
    reason: Mapped[str] = mapped_column(String(160), nullable=False)
    breakdown: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    origin_attribute: Mapped[str | None] = mapped_column(String(16))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    local_date: Mapped[date] = mapped_column(Date, nullable=False)


class PlayerProgress(Base):
    __tablename__ = "player_progress"
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    total_xp: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    level: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    rank: Mapped[str] = mapped_column(String(1), nullable=False, server_default="E")
    updated_at: Mapped[datetime] = UPDATED()


class AttributeProgress(Base):
    __tablename__ = "attribute_progress"
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    attribute: Mapped[str] = mapped_column(String(16), primary_key=True)
    xp: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    level: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    development_score: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    last_evidence_date: Mapped[date | None] = mapped_column(Date)
    updated_at: Mapped[datetime] = UPDATED()


class ProgressSnapshot(Base):
    __tablename__ = "progress_snapshots"
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    local_date: Mapped[date] = mapped_column(Date, primary_key=True)
    attribute: Mapped[str] = mapped_column(String(16), primary_key=True)
    development_score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    xp: Mapped[int] = mapped_column(Integer, nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False)


class Achievement(Base):
    __tablename__ = "achievements"
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    unlocked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


# ---------------------------------------------------------------- intelligence, audit, sync

class PlanningDecision(Base):
    """The System Log: every adaptation, with reasons."""
    __tablename__ = "planning_decisions"
    __table_args__ = (_enum("source", ["planner", "feedback", "user", "rollover", "ai", "progression"]),
                      Index("ix_decisions_player_time", "player_id", "occurred_at"))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    player_id: Mapped[uuid.UUID] = player_fk()
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    attribute: Mapped[str | None] = mapped_column(String(16))
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    change: Mapped[str | None] = mapped_column(Text)
    reasons: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, server_default="{}")
    expected: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(12), nullable=False)
    ref_type: Mapped[str | None] = mapped_column(String(20))
    ref_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    origin_attribute: Mapped[str | None] = mapped_column(String(16))


class InsightDismissal(Base):
    __tablename__ = "insight_dismissals"
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    key: Mapped[str] = mapped_column(String(120), primary_key=True)
    dismissed_until: Mapped[date] = mapped_column(Date, nullable=False)


class Event(Base):
    """Sync outbox: written in the same transaction as each change."""
    __tablename__ = "events"
    __table_args__ = (Index("ix_events_player_seq", "player_id", "seq"),)
    seq: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    player_id: Mapped[uuid.UUID] = player_fk()
    type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(64))
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = CREATED()


class AiRequest(Base):
    __tablename__ = "ai_requests"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    player_id: Mapped[uuid.UUID] = player_fk()
    feature: Mapped[str] = mapped_column(String(40), nullable=False)
    provider: Mapped[str | None] = mapped_column(String(80))
    model: Mapped[str | None] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    tokens_in: Mapped[int | None] = mapped_column(Integer)
    tokens_out: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = CREATED()


class InteractionEvent(Base):
    """Append-only first-session interaction ledger (docs/data/INTERACTION_TELEMETRY_CONTRACT.md).
    Named product interactions only: no input values, free text, coordinates or replays."""
    __tablename__ = "interaction_events"
    __table_args__ = (_enum("event_name", list(EVENTS)), _enum("screen_id", list(SCREENS)), _enum("result", list(RESULTS)),
                      _enum("event_class", list(EVENT_CLASSES)),
                      CheckConstraint("cta_id IS NULL OR cta_id IN (%s)" % ",".join(f"'{c}'" for c in CTAS), name="ck_cta_id"),
                      CheckConstraint("reason_code IS NULL OR reason_code IN (%s)" % ",".join(f"'{r}'" for r in REASONS), name="ck_reason_code"),
                      CheckConstraint("subject_type IS NULL OR subject_type IN (%s)" % ",".join(f"'{t}'" for t in SUBJECTS), name="ck_subject_type"),
                      UniqueConstraint("player_id", "session_id", "sequence", name="uq_interaction_sequence"),
                      Index("ix_interactions_player_time", "player_id", "received_at"))
    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    player_id: Mapped[uuid.UUID] = player_fk()
    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_at: Mapped[datetime] = CREATED()
    event_name: Mapped[str] = mapped_column(String(40), nullable=False)
    event_class: Mapped[str] = mapped_column(String(10), nullable=False)   # setup is never counted as a quest attempt
    screen_id: Mapped[str] = mapped_column(String(20), nullable=False)
    journey_version: Mapped[str] = mapped_column(String(16), nullable=False)
    stage_before: Mapped[str] = mapped_column(String(24), nullable=False)
    stage_after: Mapped[str] = mapped_column(String(24), nullable=False)
    subject_type: Mapped[str | None] = mapped_column(String(12))
    subject_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    cta_id: Mapped[str | None] = mapped_column(String(24))
    result: Mapped[str] = mapped_column(String(12), nullable=False)
    reason_code: Mapped[str | None] = mapped_column(String(24))
    context: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    schema_version: Mapped[int] = mapped_column(SmallInteger, nullable=False)


class VoicePreference(Base):
    __tablename__ = "voice_preferences"
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    consented_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    destination_hash: Mapped[str | None] = mapped_column(String(64))
    destination_last4: Mapped[str | None] = mapped_column(String(4))
    updated_at: Mapped[datetime] = UPDATED()


class PracticeSession(Base):
    __tablename__ = "practice_sessions"
    __table_args__ = (UniqueConstraint("player_id", "local_date", name="uq_practice_player_day"),
                     CheckConstraint("xp_awarded >= 0 AND xp_awarded <= 10", name="ck_practice_xp"))
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    local_date: Mapped[date] = mapped_column(Date, nullable=False)
    topic_key: Mapped[str] = mapped_column(String(24), nullable=False)
    attribute: Mapped[str] = mapped_column(String(16), nullable=False)
    goal_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("goals.id", ondelete="SET NULL"))
    quest_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("quests.id", ondelete="SET NULL"))
    context_title: Mapped[str] = mapped_column(String(160), nullable=False)
    source: Mapped[str] = mapped_column(String(24), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    questions: Mapped[list] = mapped_column(JSONB, nullable=False)
    answers: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    xp_awarded: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = CREATED()
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    origin_attribute: Mapped[str | None] = mapped_column(String(16))


class QuestBuild(Base):
    """A quest Strata builds for one player from their lane, style and answers. `content` keeps answer keys server-side."""
    __tablename__ = "quest_builds"
    __table_args__ = (_enum("lane", ATTRS), _enum("style", ["mission", "battle", "match", "flashcards"]),
                      _enum("status", ["building", "ready", "failed", "accepted", "dismissed"]),
                      CheckConstraint("feedback IS NULL OR feedback IN ('spot_on','too_easy','too_hard','not_for_me')", name="ck_feedback"),
                      CheckConstraint("xp_awarded >= 0 AND xp_awarded <= 10", name="ck_build_xp"))
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    lane: Mapped[str] = mapped_column(String(16), nullable=False)
    style: Mapped[str] = mapped_column(String(16), nullable=False)
    answers: Mapped[list] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="building")
    eta_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[dict | None] = mapped_column(JSONB)
    plays: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    xp_awarded: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    quest_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("quests.id", ondelete="SET NULL"))
    feedback: Mapped[str | None] = mapped_column(String(16))
    error: Mapped[str | None] = mapped_column(String(160))
    created_at: Mapped[datetime] = CREATED()
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    origin_lane: Mapped[str | None] = mapped_column(String(16))


class InternetCall(Base):
    __tablename__ = "internet_calls"
    __table_args__ = (
        _enum("status", ["ringing", "active", "ended", "declined", "missed"]),
        Index("uq_internet_active_player", "player_id", unique=True,
              postgresql_where=text("status IN ('ringing','active')")),
    )
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    device_session: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(12), nullable=False)
    turns: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    busy_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    events: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    created_at: Mapped[datetime] = CREATED()
    updated_at: Mapped[datetime] = UPDATED()


class VoiceCall(Base):
    __tablename__ = "voice_calls"
    __table_args__ = (
        _enum("mode", ["preview", "live"]),
        _enum("status", ["previewed", "prepared", "submitting", "queued", "ringing", "in_progress", "completed", "busy", "no_answer", "failed", "canceled", "unknown"]),
        Index("ix_voice_player_time", "player_id", "created_at"),
        Index("uq_voice_active_player", "player_id", unique=True, postgresql_where=text(
            "mode='live' AND status IN ('prepared','submitting','queued','ringing','in_progress','unknown')")),
    )
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    mode: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    destination_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    destination_last4: Mapped[str] = mapped_column(String(4), nullable=False)
    script_version: Mapped[str] = mapped_column(String(32), nullable=False)
    script: Mapped[str] = mapped_column(Text, nullable=False)
    provider_sid: Mapped[str | None] = mapped_column(String(34), unique=True)
    events: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    created_at: Mapped[datetime] = CREATED()
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = UPDATED()


class QuestActionPlan(Base):
    """Private cue/first-step plan, separate from evidence and notification consent."""
    __tablename__ = "quest_action_plans"
    __table_args__ = (_enum("cue_key", ["open_quest", "after_breakfast", "after_work", "custom"]),)
    quest_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("quests.id", ondelete="CASCADE"), primary_key=True)
    player_id: Mapped[uuid.UUID] = player_fk()
    revision: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, default=uuid.uuid4)
    cue_key: Mapped[str] = mapped_column(String(24), nullable=False)
    cue_text: Mapped[str] = mapped_column(String(120), nullable=False)
    first_step: Mapped[str] = mapped_column(String(500), nullable=False)
    quest_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    rehearsed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = CREATED()
    updated_at: Mapped[datetime] = UPDATED()


class SupportDecision(Base):
    """Replayable in-app support decisions; no private notes or raw model text."""
    __tablename__ = "support_decisions"
    __table_args__ = (Index("ix_support_player_time", "player_id", "created_at"),)
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    quest_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("quests.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = CREATED()
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    context_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    context: Mapped[dict] = mapped_column(JSONB, nullable=False)
    decision: Mapped[dict] = mapped_column(JSONB, nullable=False)


class ScanDraft(Base):
    """One Work & Contribution or Body scan per player: the tap-first draft, its revision and the accepted route's ids
    (docs/data/DOMAIN_SCAN_CONTRACT.md). Only allow-listed catalogue keys are stored; the optional note stays private."""
    __tablename__ = "scan_drafts"
    __table_args__ = (_enum("lane", ["work", "body"]), _enum("status", ["draft", "completed", "skipped"]),)
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    lane: Mapped[str] = mapped_column(String(12), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    catalogue_version: Mapped[str] = mapped_column(String(16), nullable=False)
    data: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default="draft")
    proposal: Mapped[dict | None] = mapped_column(JSONB)   # last candidate route shown; acceptance is checked against it
    accepted: Mapped[dict | None] = mapped_column(JSONB)   # {goal_id, quest_ids, candidates}: what approval created
    updated_at: Mapped[datetime] = UPDATED()


class CareerSource(Base):
    """A CV the player uploaded for their Career route (DATA-DOMAIN-SCANS-001, source ingest contract).
    The file and its text are discarded after reading; only the derived skill list, its hash and provenance are kept."""
    __tablename__ = "career_sources"
    __table_args__ = (_enum("kind", ["resume_upload"]), _enum("purpose", ["career_route_draft"]))
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    kind: Mapped[str] = mapped_column(String(16), nullable=False, server_default="resume_upload")
    purpose: Mapped[str] = mapped_column(String(24), nullable=False, server_default="career_route_draft")
    filename: Mapped[str] = mapped_column(String(120), nullable=False)
    source_hash: Mapped[str] = mapped_column(String(64), nullable=False)       # sha256 of the uploaded bytes
    skills: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    summary_version: Mapped[str] = mapped_column(String(24), nullable=False)
    created_at: Mapped[datetime] = CREATED()
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))   # removal blocks further use


# ---------------------------------------------------------------- six lanes (0014)

class LaneArchive(Base):
    """What the migrations merged or mapped, one JSON row per Player and table, so a downgrade is exact."""
    __tablename__ = "lane_archive_v1"
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    table_name: Mapped[str] = mapped_column(String(32), primary_key=True)
    rows: Mapped[list] = mapped_column(JSONB, nullable=False)
    archived_at: Mapped[datetime] = CREATED()


class LaneSuggestion(Base):
    """An offer the Player answers: move a skill to a new lane, or change a lane's strength. Nothing changes on its own."""
    __tablename__ = "lane_suggestions"
    __table_args__ = (_enum("kind", ["refile", "priority"]), _enum("status", ["pending", "accepted", "dismissed"]),
                      Index("uq_lane_suggestion_pending", "player_id", "kind", "attribute",
                            text("coalesce(skill_id, '00000000-0000-0000-0000-000000000000')"), unique=True,
                            postgresql_where=text("status = 'pending'")))
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    kind: Mapped[str] = mapped_column(String(12), nullable=False)
    attribute: Mapped[str] = mapped_column(String(16), nullable=False)
    skill_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"))
    proposal: Mapped[dict] = mapped_column(JSONB, nullable=False)
    reason: Mapped[str] = mapped_column(String(200), nullable=False)
    rule_version: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default="pending")
    snooze_until: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = CREATED()
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LaneMove(Base):
    __tablename__ = "lane_moves"
    __table_args__ = (_enum("source", ["refile", "player"]),)
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    skill_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("skills.id", ondelete="SET NULL"))
    from_attribute: Mapped[str] = mapped_column(String(16), nullable=False)
    to_attribute: Mapped[str] = mapped_column(String(16), nullable=False)
    source: Mapped[str] = mapped_column(String(12), nullable=False)
    affected: Mapped[dict] = mapped_column(JSONB, nullable=False)
    moved_at: Mapped[datetime] = CREATED()
    undone_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# ---------------------------------------------------------------- closed circle (0016)

class Invite(Base):
    """One person's way in. Only a hash of the code is kept; the label is the founders' own note of who it's for."""
    __tablename__ = "invites"
    id: Mapped[uuid.UUID] = PK()
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    label: Mapped[str] = mapped_column(String(80), nullable=False, server_default="")
    created_at: Mapped[datetime] = CREATED()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    used_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="SET NULL"))


class PrivacyNotice(Base):
    """Which version of the privacy note someone read, and when."""
    __tablename__ = "privacy_notices"
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    version: Mapped[str] = mapped_column(String(20), nullable=False)
    accepted_at: Mapped[datetime] = CREATED()


class Feedback(Base):
    """A note to the founders, with the name of the screen it was sent from."""
    __tablename__ = "feedback"
    __table_args__ = (_enum("kind", ["problem", "idea", "liked"]),)
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    kind: Mapped[str] = mapped_column(String(10), nullable=False)
    screen: Mapped[str] = mapped_column(String(24), nullable=False)
    note: Mapped[str] = mapped_column(String(2000), nullable=False)
    created_at: Mapped[datetime] = CREATED()


# ---------------------------------------------------------------- character and the way back (0015)

class CharacterMoment(Base):
    """A quiet line after an act, a surprise title, or the Player's own words. Only ever added; the Player can hide one."""
    __tablename__ = "character_moments"
    __table_args__ = (_enum("kind", ["whisper", "title", "kept"]),
                      Index("uq_whisper_day", "player_id", "local_date", unique=True, postgresql_where=text("kind = 'whisper'")))
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    kind: Mapped[str] = mapped_column(String(8), nullable=False)
    line_key: Mapped[str | None] = mapped_column(String(40))
    note: Mapped[str | None] = mapped_column(String(300))
    quest_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("quests.id", ondelete="SET NULL"))
    local_date: Mapped[date] = mapped_column(Date, nullable=False)
    hidden_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = CREATED()


class ReturnPath(Base):
    """One gentle way back to a Strong lane. The Player never sees a count, a gap or this row."""
    __tablename__ = "return_paths"
    __table_args__ = (_enum("status", ["active", "returned", "asked", "off"]),
                      Index("uq_return_path_active", "player_id", unique=True, postgresql_where=text("status IN ('active','asked')")))
    id: Mapped[uuid.UUID] = PK()
    player_id: Mapped[uuid.UUID] = player_fk()
    attribute: Mapped[str] = mapped_column(String(16), nullable=False)
    enjoying: Mapped[str] = mapped_column(String(16), nullable=False)      # the lane they are giving energy to now
    goal_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("goals.id", ondelete="SET NULL"))
    base_quest_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("quests.id", ondelete="SET NULL"))
    base_title: Mapped[str] = mapped_column(String(160), nullable=False)
    full_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    anchor_title: Mapped[str | None] = mapped_column(String(160))          # it sits right after something they already do
    step: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    not_today_count: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    next_on: Mapped[date] = mapped_column(Date, nullable=False)            # the next shaped quest is offered from this day
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default="active")
    created_at: Mapped[datetime] = CREATED()
    updated_at: Mapped[datetime] = UPDATED()
