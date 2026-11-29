"""Activation correction (docs/vision/ACTIVATION_CORRECTION_2026-11-10.md).

A close migration (D71): additive, data-preserving and reversible. Self-contained (no app imports): the
allow-lists below are frozen copies of app/domain/activation.py at revision 0005.

* players: the account-level planning-data notice and the Settings switch for planner use of profile answers.
* xp_ledger: a negative amount is allowed only for an auditable `reversal:` entry (services/corrections.py).
* interaction_events: setup events, and an `event_class` so setup is never counted as a quest attempt.
* career_sources: an uploaded CV's derived skill list and provenance (the file and its text are not kept).
* scan_drafts: Career drafts move to scan-v2 (four outcomes, one note). Legacy outcomes map to the nearest
  new one; original drafts are archived for rollback; unaccepted Career proposals are cleared
  because their first quests could be setup tasks.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

OLD_EVENTS = ["activation.landing_viewed", "activation.primary_cta_impressed", "activation.primary_cta_activated",
              "activation.alternative_selected", "activation.lane_explained", "activation.target_saved",
              "activation.target_skipped", "activation.exited", "quest.opened", "quest.started", "quest.outcome_recorded",
              "reward.receipt_viewed", "ui.error_presented"]
NEW_EVENTS = ["setup.scan_opened", "setup.scan_skipped", "setup.cv_added", "setup.cv_removed", "setup.route_drafted",
              "setup.route_accepted", "setup.notice_dismissed"]
OLD_SCREENS = ["status", "activation", "quest_brief", "quest_focus", "quest_debrief", "quest_reward"]
NEW_SCREENS = ["scan", "settings"]
OLD_CTAS = ["start_mission", "choose_alternative", "continue_mission", "exit_tutorial", "explain_lane", "save_target",
            "skip_target", "next_mission"]
NEW_CTAS = ["scan_career", "scan_body", "upload_cv", "skip_cv", "dismiss_notice"]
CLASSES = ["journey", "setup", "attempt", "reward", "ui"]
LEGACY_OUTCOME = {"career_switch": "job_search", "promotion": "learn_skill", "certification": "learn_skill"}
DROPPED_CAREER_FIELDS = ["also_path", "edge", "tags", "share_note", "step"]


def _in(col: str, values: list[str], nullable: bool = False) -> str:
    listed = f"{col} IN ({','.join(repr(v) for v in values)})"
    return f"{col} IS NULL OR {listed}" if nullable else listed


def _checks(events: list[str], screens: list[str], ctas: list[str]) -> None:
    for name in ("ck_event_name", "ck_screen_id", "ck_cta_id"):
        op.drop_constraint(name, "interaction_events", type_="check")
    op.create_check_constraint("ck_event_name", "interaction_events", _in("event_name", events))
    op.create_check_constraint("ck_screen_id", "interaction_events", _in("screen_id", screens))
    op.create_check_constraint("ck_cta_id", "interaction_events", _in("cta_id", ctas, True))


def upgrade() -> None:
    op.add_column("players", sa.Column("planner_uses_profile", sa.Boolean, nullable=False, server_default=sa.text("true")))
    op.add_column("players", sa.Column("planning_notice_seen_at", sa.DateTime(timezone=True)))

    op.drop_constraint("ck_amount", "xp_ledger", type_="check")
    op.create_check_constraint("ck_amount", "xp_ledger", "amount >= 0 OR idempotency_key LIKE 'reversal:%'")

    op.add_column("interaction_events", sa.Column("event_class", sa.String(10)))
    op.execute("""UPDATE interaction_events SET event_class = CASE split_part(event_name, '.', 1)
                  WHEN 'activation' THEN 'journey' WHEN 'quest' THEN 'attempt' WHEN 'reward' THEN 'reward' ELSE 'ui' END""")
    op.alter_column("interaction_events", "event_class", nullable=False)
    op.create_check_constraint("ck_event_class", "interaction_events", _in("event_class", CLASSES))
    _checks(OLD_EVENTS + NEW_EVENTS, OLD_SCREENS + NEW_SCREENS, OLD_CTAS + NEW_CTAS)

    op.create_table(
        "career_sources",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(16), server_default="resume_upload", nullable=False),
        sa.Column("purpose", sa.String(24), server_default="career_route_draft", nullable=False),
        sa.Column("filename", sa.String(120), nullable=False),
        sa.Column("source_hash", sa.String(64), nullable=False),
        sa.Column("skills", JSONB, server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("summary_version", sa.String(24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("kind IN ('resume_upload')", name="ck_kind"),
        sa.CheckConstraint("purpose IN ('career_route_draft')", name="ck_purpose"),
    )
    op.create_index("ix_career_sources_player_id", "career_sources", ["player_id"])

    op.execute("""CREATE TABLE scan_draft_0005_archive AS
                  SELECT player_id, lane, revision, catalogue_version, data, status, proposal
                  FROM scan_drafts WHERE lane = 'career'""")

    for old, new in LEGACY_OUTCOME.items():
        op.execute(f"""UPDATE scan_drafts SET data = jsonb_set(data, '{{outcome}}', '"{new}"')
                       WHERE lane = 'career' AND data->>'outcome' = '{old}'""")
    dropped = " - ".join(f"'{f}'" for f in DROPPED_CAREER_FIELDS)
    op.execute(f"UPDATE scan_drafts SET data = data - {dropped}, catalogue_version = 'scan-v2' WHERE lane = 'career'")
    op.execute("UPDATE scan_drafts SET proposal = NULL WHERE lane = 'career' AND status <> 'completed'")


def downgrade() -> None:
    # The old schema cannot represent new data. Refuse before touching anything rather than erase history.
    used = op.get_bind().execute(sa.text("""SELECT
        EXISTS (SELECT 1 FROM career_sources)
        OR EXISTS (SELECT 1 FROM interaction_events WHERE event_class = 'setup')
        OR EXISTS (SELECT 1 FROM xp_ledger WHERE idempotency_key LIKE 'reversal:%'
                   OR idempotency_key = 'activation:first_clear')
        OR EXISTS (SELECT 1 FROM players WHERE planning_notice_seen_at IS NOT NULL OR NOT planner_uses_profile)
        OR EXISTS (SELECT 1 FROM scan_drafts d LEFT JOIN scan_draft_0005_archive a
                   ON a.player_id = d.player_id AND a.lane = d.lane
                   WHERE d.lane = 'career' AND (a.player_id IS NULL OR d.revision <> a.revision OR d.status <> a.status))
        """)).scalar()
    if used:
        raise RuntimeError("0005 has live data that 0004 cannot represent. Keep the schema and roll forward, "
                           "or restore the verified pre-deployment backup. No data was deleted.")
    op.execute("""UPDATE scan_drafts d SET data = a.data, catalogue_version = a.catalogue_version, proposal = a.proposal
                  FROM scan_draft_0005_archive a WHERE d.player_id = a.player_id AND d.lane = a.lane""")
    op.drop_table("scan_draft_0005_archive")
    op.drop_index("ix_career_sources_player_id", table_name="career_sources")
    op.drop_table("career_sources")
    _checks(OLD_EVENTS, OLD_SCREENS, OLD_CTAS)
    op.drop_constraint("ck_event_class", "interaction_events", type_="check")
    op.drop_column("interaction_events", "event_class")
    op.drop_constraint("ck_amount", "xp_ledger", type_="check")
    op.create_check_constraint("ck_amount", "xp_ledger", "amount >= 0")
    op.drop_column("players", "planning_notice_seen_at")
    op.drop_column("players", "planner_uses_profile")
