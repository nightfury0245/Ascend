"""Account-owned foreground internet calls; metadata only."""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("internet_calls",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("device_session", UUID(as_uuid=True)),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("turns", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("busy_until", sa.DateTime(timezone=True)),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("events", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('ringing','active','ended','declined','missed')", name="ck_internet_calls_status"))
    op.create_index("ix_internet_calls_player_id", "internet_calls", ["player_id"])
    op.create_index("uq_internet_active_player", "internet_calls", ["player_id"], unique=True,
                    postgresql_where=sa.text("status IN ('ringing','active')"))


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT EXISTS(SELECT 1 FROM internet_calls)")):
        raise RuntimeError("Export/remove internet call metadata before downgrade; nothing deleted.")
    op.drop_table("internet_calls")
