"""Invites, the privacy note and feedback for a small invited circle.

Three new tables and no change to any other. A downgrade sets them aside under another name instead of dropping them,
and a later upgrade brings them back, so nobody's words are lost.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None

TABLES = ("invites", "privacy_notices", "feedback")


def _id():
    return sa.Column("id", UUID(as_uuid=True), primary_key=True)


def _player():
    return sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False)


def _at(name):
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())


def upgrade() -> None:
    have = set(sa.inspect(op.get_bind()).get_table_names())
    if {f"{t}_v16" for t in TABLES} <= have:
        for t in TABLES:
            op.rename_table(f"{t}_v16", t)
        return
    op.create_table("invites", _id(), sa.Column("code_hash", sa.String(64), nullable=False, unique=True),
                    sa.Column("label", sa.String(80), nullable=False, server_default=""), _at("created_at"),
                    sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False), sa.Column("used_at", sa.DateTime(timezone=True)),
                    sa.Column("revoked_at", sa.DateTime(timezone=True)),
                    sa.Column("used_by", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="SET NULL")))
    op.create_table("privacy_notices", _id(), _player(), sa.Column("version", sa.String(20), nullable=False), _at("accepted_at"))
    op.create_index("ix_privacy_notices_player_id", "privacy_notices", ["player_id"])
    op.create_table("feedback", _id(), _player(), sa.Column("kind", sa.String(10), nullable=False),
                    sa.Column("screen", sa.String(24), nullable=False), sa.Column("note", sa.String(2000), nullable=False), _at("created_at"),
                    sa.CheckConstraint("kind IN ('problem','idea','liked')", name="ck_kind"))
    op.create_index("ix_feedback_player_id", "feedback", ["player_id"])


def downgrade() -> None:
    for t in TABLES:
        op.rename_table(t, f"{t}_v16")
