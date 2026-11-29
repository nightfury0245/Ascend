"""In-app adaptive support audit and explicit feedback provenance. No historical ratings are inferred."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    for name in ("feel_explicit", "engagement_explicit"):
        op.add_column("quest_feedback", sa.Column(name, sa.Boolean, nullable=False, server_default=sa.text("false")))
    op.create_table("support_decisions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("quest_id", UUID(as_uuid=True), sa.ForeignKey("quests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("policy_version", sa.String(32), nullable=False),
        sa.Column("context_hash", sa.String(64), nullable=False),
        sa.Column("context", JSONB, nullable=False), sa.Column("decision", JSONB, nullable=False))
    op.create_index("ix_support_player_time", "support_decisions", ["player_id", "created_at"])


def downgrade():
    connection = op.get_bind()
    if connection.scalar(sa.text("SELECT EXISTS (SELECT 1 FROM support_decisions) OR EXISTS "
                                  "(SELECT 1 FROM quest_feedback WHERE feel_explicit OR engagement_explicit)")):
        raise RuntimeError("Export support decisions and explicit feedback before downgrading 0006; rollback would lose audit data.")
    op.drop_table("support_decisions")
    op.drop_column("quest_feedback", "engagement_explicit")
    op.drop_column("quest_feedback", "feel_explicit")
