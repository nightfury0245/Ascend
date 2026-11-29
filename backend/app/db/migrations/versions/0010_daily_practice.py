"""Owned daily five-question sessions; answer keys remain server-side."""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("practice_sessions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("local_date", sa.Date(), nullable=False),
        sa.Column("topic_key", sa.String(24), nullable=False),
        sa.Column("attribute", sa.String(16), nullable=False),
        sa.Column("goal_id", UUID(as_uuid=True), sa.ForeignKey("goals.id", ondelete="SET NULL")),
        sa.Column("quest_id", UUID(as_uuid=True), sa.ForeignKey("quests.id", ondelete="SET NULL")),
        sa.Column("context_title", sa.String(160), nullable=False),
        sa.Column("source", sa.String(24), nullable=False),
        sa.Column("policy_version", sa.String(32), nullable=False),
        sa.Column("questions", JSONB, nullable=False),
        sa.Column("answers", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("xp_awarded", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("player_id", "local_date", name="uq_practice_player_day"),
        sa.CheckConstraint("xp_awarded >= 0 AND xp_awarded <= 10", name="ck_practice_xp"))
    op.create_index("ix_practice_sessions_player_id", "practice_sessions", ["player_id"])


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT EXISTS(SELECT 1 FROM practice_sessions)")):
        raise RuntimeError("Export/remove practice sessions before downgrade; no data was deleted.")
    op.drop_table("practice_sessions")
