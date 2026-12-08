"""Breaks, tomorrow's pinned quest, and closed days that were planned rest (for the showing-up streak)."""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("breaks",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("ends_on IS NULL OR ends_on >= starts_on", name="ck_break_dates"))
    op.create_index("ix_breaks_player_id", "breaks", ["player_id"])
    op.create_table("tomorrow_pins",
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("local_date", sa.Date(), primary_key=True),
        sa.Column("quest_id", UUID(as_uuid=True), sa.ForeignKey("quests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.add_column("day_summaries", sa.Column("rest", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.execute("UPDATE day_summaries s SET rest = true FROM daily_plans p "
               "WHERE p.player_id = s.player_id AND p.local_date = s.local_date AND p.mode = 'rest'")


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT EXISTS(SELECT 1 FROM breaks) OR EXISTS(SELECT 1 FROM tomorrow_pins)")):
        raise RuntimeError("Export/remove breaks and pins before downgrade; no data was deleted.")
    op.drop_column("day_summaries", "rest")
    op.drop_table("tomorrow_pins")
    op.drop_table("breaks")
