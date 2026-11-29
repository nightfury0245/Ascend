"""Optional Career cue/first-step plans. No reward or calling changes."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("quest_action_plans",
        sa.Column("quest_id", UUID(as_uuid=True), sa.ForeignKey("quests.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("revision", UUID(as_uuid=True), nullable=False),
        sa.Column("cue_key", sa.String(24), nullable=False), sa.Column("cue_text", sa.String(120), nullable=False),
        sa.Column("first_step", sa.String(500), nullable=False), sa.Column("quest_hash", sa.String(64), nullable=False),
        sa.Column("policy_version", sa.String(32), nullable=False),
        sa.Column("rehearsed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("cue_key IN ('open_quest','after_breakfast','after_work','custom')", name="ck_cue_key"))
    op.create_index("ix_quest_action_plans_player_id", "quest_action_plans", ["player_id"])


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT EXISTS(SELECT 1 FROM quest_action_plans)")):
        raise RuntimeError("Export/remove saved action plans before downgrading 0008; no data was deleted.")
    op.drop_table("quest_action_plans")
