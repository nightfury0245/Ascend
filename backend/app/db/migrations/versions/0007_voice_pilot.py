"""Operator-only calling pilot: consent, durable outbox and masked audit. No automatic calling enrollment."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("voice_preferences",
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("enabled", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("consented_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.create_table("voice_calls",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("mode", sa.String(10), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("destination_hash", sa.String(64), nullable=False),
        sa.Column("destination_last4", sa.String(4), nullable=False),
        sa.Column("script_version", sa.String(32), nullable=False), sa.Column("script", sa.Text, nullable=False),
        sa.Column("provider_sid", sa.String(34), unique=True),
        sa.Column("events", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("submitted_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("mode IN ('preview','live')", name="ck_mode"),
        sa.CheckConstraint("status IN ('previewed','prepared','submitting','queued','ringing','in_progress','completed','busy','no_answer','failed','canceled','unknown')", name="ck_status"))
    op.create_index("ix_voice_player_time", "voice_calls", ["player_id", "created_at"])
    op.create_index("uq_voice_active_player", "voice_calls", ["player_id"], unique=True,
        postgresql_where=sa.text("mode='live' AND status IN ('prepared','submitting','queued','ringing','in_progress','unknown')"))


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT to_regclass('scan_draft_0005_archive')")) is None:
        raise RuntimeError("This host applied legacy 0005 without a rollback archive. Use a forward fix or restore its verified backup; automatic downgrade is refused.")
    if op.get_bind().scalar(sa.text("SELECT EXISTS(SELECT 1 FROM voice_calls) OR EXISTS(SELECT 1 FROM voice_preferences WHERE consented_at IS NOT NULL)")):
        raise RuntimeError("Export voice consent and call audit before downgrading 0007; no audit was deleted.")
    op.drop_table("voice_calls")
    op.drop_table("voice_preferences")
