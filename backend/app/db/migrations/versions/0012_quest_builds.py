"""Quest Builder: quests Strata builds from a player's lane, play style and answers."""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("quest_builds",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lane", sa.String(16), nullable=False),
        sa.Column("style", sa.String(16), nullable=False),
        sa.Column("answers", JSONB, nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="building"),
        sa.Column("eta_seconds", sa.Integer(), nullable=False),
        sa.Column("content", JSONB),
        sa.Column("plays", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("xp_awarded", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("quest_id", UUID(as_uuid=True), sa.ForeignKey("quests.id", ondelete="SET NULL")),
        sa.Column("feedback", sa.String(16)),
        sa.Column("error", sa.String(160)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("lane IN ('money','career','relationships','workout','health')", name="ck_lane"),
        sa.CheckConstraint("style IN ('mission','battle','match','flashcards')", name="ck_style"),
        sa.CheckConstraint("status IN ('building','ready','failed','accepted','dismissed')", name="ck_status"),
        sa.CheckConstraint("feedback IS NULL OR feedback IN ('spot_on','too_easy','too_hard','not_for_me')", name="ck_feedback"),
        sa.CheckConstraint("xp_awarded >= 0 AND xp_awarded <= 10", name="ck_build_xp"))
    op.create_index("ix_quest_builds_player_id", "quest_builds", ["player_id"])


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT EXISTS(SELECT 1 FROM quest_builds)")):
        raise RuntimeError("Export/remove quest builds before downgrade; no data was deleted.")
    op.drop_table("quest_builds")
