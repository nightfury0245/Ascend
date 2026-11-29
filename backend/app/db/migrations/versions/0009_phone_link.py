"""Account-owned phone linkage. A hash/last4 is not ownership verification."""
import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("voice_preferences", sa.Column("destination_hash", sa.String(64)))
    op.add_column("voice_preferences", sa.Column("destination_last4", sa.String(4)))
    # Existing pilot consent never implied that a user linked their phone.
    op.execute("UPDATE voice_preferences SET enabled=false")
    op.execute("UPDATE voice_calls SET status='canceled', events=events || '[{\"status\":\"canceled\",\"reason\":\"phone_link_required\"}]'::jsonb WHERE status='prepared'")


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT EXISTS(SELECT 1 FROM voice_preferences WHERE destination_hash IS NOT NULL)")):
        raise RuntimeError("Unlink saved phone destinations before downgrading 0009; no data was deleted.")
    op.drop_column("voice_preferences", "destination_last4")
    op.drop_column("voice_preferences", "destination_hash")
