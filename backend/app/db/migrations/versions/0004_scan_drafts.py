"""Career and Workout scan drafts (VISION-DOMAIN-SCANS, DATA-DOMAIN-SCANS-001).

A close migration (D71): additive, data-preserving and reversible. Self-contained (no app imports).
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scan_drafts",
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("lane", sa.String(12), primary_key=True),
        sa.Column("revision", sa.Integer, server_default="0", nullable=False),
        sa.Column("catalogue_version", sa.String(16), nullable=False),
        sa.Column("data", JSONB, server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("status", sa.String(10), server_default="draft", nullable=False),
        sa.Column("proposal", JSONB),
        sa.Column("accepted", JSONB),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("lane IN ('career','workout')", name="ck_lane"),
        sa.CheckConstraint("status IN ('draft','completed','skipped')", name="ck_status"),
    )


def downgrade() -> None:
    op.drop_table("scan_drafts")
