"""Act I activation stage and the interaction-event ledger (VISION-FIRST-SESSION, DATA-UX-001).

A close migration (D71): additive, data-preserving and reversible.
Players who already completed a quest are past their first session, so they start at `activated`
and never see the Act I rail; everyone else starts at `initialized`.

Self-contained on purpose (no app imports): the allow-lists below are frozen copies of
app/domain/activation.py at revision 0003.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

STAGES = ["initialized", "activation_landing_seen", "mission_choice_opened", "mission_selected", "quest_opened",
          "quest_started", "outcome_recorded", "receipt_seen", "activated", "exited"]
EVENTS = ["activation.landing_viewed", "activation.primary_cta_impressed", "activation.primary_cta_activated",
          "activation.alternative_selected", "activation.lane_explained", "activation.target_saved",
          "activation.target_skipped", "activation.exited", "quest.opened", "quest.started", "quest.outcome_recorded",
          "reward.receipt_viewed", "ui.error_presented"]
SCREENS = ["status", "activation", "quest_brief", "quest_focus", "quest_debrief", "quest_reward"]
CTAS = ["start_mission", "choose_alternative", "continue_mission", "exit_tutorial", "explain_lane", "save_target",
        "skip_target", "next_mission"]
RESULTS = ["shown", "accepted", "declined", "completed", "deferred", "error", "dismissed"]
REASONS = ["different_lane", "too_long", "not_today", "prefer_dashboard", "know_the_app", "other",
           "network", "server", "validation"]
SUBJECTS = ["quest", "goal"]


def _in(col: str, values: list[str], nullable: bool = False) -> str:
    listed = f"{col} IN ({','.join(repr(v) for v in values)})"
    return f"{col} IS NULL OR {listed}" if nullable else listed


def upgrade() -> None:
    op.add_column("players", sa.Column("activation_stage", sa.String(24), nullable=False, server_default="initialized"))
    op.add_column("players", sa.Column("activation_quest_id", UUID(as_uuid=True), nullable=True))
    op.create_foreign_key("players_activation_quest_id_fkey", "players", "quests", ["activation_quest_id"], ["id"],
                          ondelete="SET NULL")
    op.create_check_constraint("ck_activation_stage", "players", _in("activation_stage", STAGES))
    op.execute("UPDATE players SET activation_stage = 'activated' "
               "WHERE EXISTS (SELECT 1 FROM quests q WHERE q.player_id = players.id AND q.status = 'done')")

    op.create_table(
        "interaction_events",
        sa.Column("event_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", UUID(as_uuid=True), nullable=False),
        sa.Column("sequence", sa.Integer, nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("event_name", sa.String(40), nullable=False),
        sa.Column("screen_id", sa.String(20), nullable=False),
        sa.Column("journey_version", sa.String(16), nullable=False),
        sa.Column("stage_before", sa.String(24), nullable=False),
        sa.Column("stage_after", sa.String(24), nullable=False),
        sa.Column("subject_type", sa.String(12)),
        sa.Column("subject_id", UUID(as_uuid=True)),
        sa.Column("cta_id", sa.String(24)),
        sa.Column("result", sa.String(12), nullable=False),
        sa.Column("reason_code", sa.String(24)),
        sa.Column("context", JSONB, server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("schema_version", sa.SmallInteger, nullable=False),
        sa.CheckConstraint(_in("event_name", EVENTS), name="ck_event_name"),
        sa.CheckConstraint(_in("screen_id", SCREENS), name="ck_screen_id"),
        sa.CheckConstraint(_in("result", RESULTS), name="ck_result"),
        sa.CheckConstraint(_in("cta_id", CTAS, True), name="ck_cta_id"),
        sa.CheckConstraint(_in("reason_code", REASONS, True), name="ck_reason_code"),
        sa.CheckConstraint(_in("subject_type", SUBJECTS, True), name="ck_subject_type"),
        sa.UniqueConstraint("player_id", "session_id", "sequence", name="uq_interaction_sequence"),
    )
    op.create_index("ix_interaction_events_player_id", "interaction_events", ["player_id"])
    op.create_index("ix_interactions_player_time", "interaction_events", ["player_id", "received_at"])


def downgrade() -> None:
    op.drop_table("interaction_events")
    op.drop_constraint("ck_activation_stage", "players", type_="check")
    op.drop_constraint("players_activation_quest_id_fkey", "players", type_="foreignkey")
    op.drop_column("players", "activation_quest_id")
    op.drop_column("players", "activation_stage")
