"""Choosing when a quest happens, the path to a goal, the way back, character moments and an optional North Star.

Additive and reversible (LLD "Attention, character and the return path"). It ships apart from 0014 so the lane
change can be tested on its own. A downgrade keeps the Player's words and choices in lane_archive_v1.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

ARCHIVED = ("moments_v15", "quests_v15", "goals_v15", "milestones_v15", "north_star_v15", "players_v15")


def _pk():
    return sa.Column("id", UUID(as_uuid=True), primary_key=True)


def _player():
    return sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False)


def _created(name="created_at"):
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())


def _archive(c, name: str, sql: str) -> None:
    c.execute(sa.text(f"""INSERT INTO lane_archive_v1 (player_id, table_name, rows)
        SELECT player_id, '{name}', jsonb_agg(row) FROM ({sql}) s GROUP BY player_id
        ON CONFLICT (player_id, table_name) DO UPDATE SET rows = EXCLUDED.rows, archived_at = now()"""))


def upgrade() -> None:
    c = op.get_bind()
    yes, no = sa.text("true"), sa.text("false")
    op.create_table("return_paths", _pk(), _player(),
        sa.Column("attribute", sa.String(16), nullable=False), sa.Column("enjoying", sa.String(16), nullable=False),
        sa.Column("goal_id", UUID(as_uuid=True), sa.ForeignKey("goals.id", ondelete="SET NULL")),
        sa.Column("base_quest_id", UUID(as_uuid=True), sa.ForeignKey("quests.id", ondelete="SET NULL")),
        sa.Column("base_title", sa.String(160), nullable=False), sa.Column("full_minutes", sa.Integer(), nullable=False),
        sa.Column("anchor_title", sa.String(160)), sa.Column("step", sa.SmallInteger(), nullable=False, server_default="0"),
        sa.Column("not_today_count", sa.SmallInteger(), nullable=False, server_default="0"),
        sa.Column("next_on", sa.Date(), nullable=False),
        sa.Column("status", sa.String(10), nullable=False, server_default="active"), _created(), _created("updated_at"),
        sa.CheckConstraint("status IN ('active','returned','asked','off')", name="ck_status"))
    op.create_index("ix_return_paths_player_id", "return_paths", ["player_id"])
    op.create_index("uq_return_path_active", "return_paths", ["player_id"], unique=True, postgresql_where=sa.text("status IN ('active','asked')"))
    op.create_table("character_moments", _pk(), _player(),
        sa.Column("kind", sa.String(8), nullable=False), sa.Column("line_key", sa.String(40)), sa.Column("note", sa.String(300)),
        sa.Column("quest_id", UUID(as_uuid=True), sa.ForeignKey("quests.id", ondelete="SET NULL")),
        sa.Column("local_date", sa.Date(), nullable=False), sa.Column("hidden_at", sa.DateTime(timezone=True)), _created(),
        sa.CheckConstraint("kind IN ('whisper','title','kept')", name="ck_kind"))
    op.create_index("ix_character_moments_player_id", "character_moments", ["player_id"])
    op.create_index("uq_whisper_day", "character_moments", ["player_id", "local_date"], unique=True, postgresql_where=sa.text("kind = 'whisper'"))

    op.add_column("quests", sa.Column("in_library", sa.Boolean(), nullable=False, server_default=no))
    op.add_column("quests", sa.Column("week_of", sa.Date()))
    op.add_column("quests", sa.Column("return_path_id", UUID(as_uuid=True), sa.ForeignKey("return_paths.id", ondelete="SET NULL", name="fk_quests_return_path")))
    op.add_column("milestones", sa.Column("estimated_minutes", sa.Integer()))
    op.add_column("goals", sa.Column("on_path", sa.Boolean(), nullable=False, server_default=no))
    op.add_column("goals", sa.Column("pace", sa.String(8), nullable=False, server_default="yours"))
    op.add_column("goals", sa.Column("has_finish", sa.Boolean(), nullable=False, server_default=yes))
    op.create_check_constraint("ck_pace", "goals", "pace IN ('lighter','yours','more')")
    op.add_column("players", sa.Column("shape_quests", sa.Boolean(), nullable=False, server_default=yes))
    op.add_column("players", sa.Column("quiet_lines", sa.Boolean(), nullable=False, server_default=yes))
    op.add_column("players", sa.Column("mind_ai", sa.Boolean(), nullable=False, server_default=no))
    op.add_column("players", sa.Column("north_star_later", sa.Date()))
    op.add_column("players", sa.Column("north_star_confirmed_at", sa.DateTime(timezone=True)))
    op.drop_constraint("ck_values_count", "north_star", type_="check")
    op.create_check_constraint("ck_values_count", "north_star", 'cardinality("values") BETWEEN 0 AND 3')
    # a North Star written before this release was the player's own choice
    c.execute(sa.text("UPDATE players p SET north_star_confirmed_at = n.updated_at FROM north_star n WHERE n.player_id = p.id"))

    # what an earlier downgrade kept
    each = "FROM lane_archive_v1 a, jsonb_array_elements(a.rows) x WHERE a.table_name = "
    c.execute(sa.text(f"INSERT INTO character_moments SELECT (jsonb_populate_record(NULL::character_moments, x)).* {each}'moments_v15'"))
    c.execute(sa.text(f"UPDATE quests q SET in_library = (x->>'in_library')::boolean, week_of = (x->>'week_of')::date {each}'quests_v15' AND q.id = (x->>'id')::uuid"))
    c.execute(sa.text(f"UPDATE goals g SET on_path = (x->>'on_path')::boolean, pace = x->>'pace', has_finish = (x->>'has_finish')::boolean {each}'goals_v15' AND g.id = (x->>'id')::uuid"))
    c.execute(sa.text(f"UPDATE milestones m SET estimated_minutes = (x->>'estimated_minutes')::int {each}'milestones_v15' AND m.id = (x->>'id')::uuid"))
    c.execute(sa.text(f"UPDATE north_star n SET \"values\" = '{{}}' {each}'north_star_v15' AND n.player_id = a.player_id"))
    c.execute(sa.text(f"""UPDATE players p SET shape_quests = (x->>'shape_quests')::boolean, quiet_lines = (x->>'quiet_lines')::boolean,
        mind_ai = (x->>'mind_ai')::boolean, north_star_later = (x->>'north_star_later')::date,
        north_star_confirmed_at = (x->>'north_star_confirmed_at')::timestamptz {each}'players_v15' AND p.id = a.player_id"""))
    c.execute(sa.text("DELETE FROM lane_archive_v1 WHERE table_name IN (" + ",".join(f"'{a}'" for a in ARCHIVED) + ")"))
    # one goal per player starts on the path: the first active one, in the player's own order
    c.execute(sa.text("""UPDATE goals SET on_path = true WHERE id IN (SELECT DISTINCT ON (player_id) id FROM goals g WHERE status = 'active'
        AND NOT EXISTS (SELECT 1 FROM goals h WHERE h.player_id = g.player_id AND h.on_path) ORDER BY player_id, position, created_at)"""))
    op.create_index("uq_goal_on_path", "goals", ["player_id"], unique=True, postgresql_where=sa.text("on_path"))


def downgrade() -> None:
    c = op.get_bind()
    _archive(c, "moments_v15", "SELECT player_id, to_jsonb(t) AS row FROM character_moments t")
    _archive(c, "quests_v15", "SELECT player_id, jsonb_build_object('id', id, 'in_library', in_library, 'week_of', week_of) AS row FROM quests WHERE in_library OR week_of IS NOT NULL")
    _archive(c, "goals_v15", "SELECT player_id, jsonb_build_object('id', id, 'on_path', on_path, 'pace', pace, 'has_finish', has_finish) AS row FROM goals")
    _archive(c, "milestones_v15", "SELECT player_id, jsonb_build_object('id', id, 'estimated_minutes', estimated_minutes) AS row FROM milestones WHERE estimated_minutes IS NOT NULL")
    _archive(c, "north_star_v15", "SELECT player_id, jsonb_build_object('empty', true) AS row FROM north_star WHERE cardinality(\"values\") = 0")
    _archive(c, "players_v15", "SELECT id AS player_id, jsonb_build_object('shape_quests', shape_quests, 'quiet_lines', quiet_lines, 'mind_ai', mind_ai, "
                               "'north_star_later', north_star_later, 'north_star_confirmed_at', north_star_confirmed_at) AS row FROM players")
    op.drop_constraint("ck_values_count", "north_star", type_="check")
    c.execute(sa.text("UPDATE north_star SET \"values\" = ARRAY['Purpose'] WHERE cardinality(\"values\") = 0"))
    op.create_check_constraint("ck_values_count", "north_star", 'cardinality("values") BETWEEN 1 AND 3')
    op.drop_column("quests", "return_path_id")
    op.drop_table("return_paths")
    op.drop_table("character_moments")
    op.drop_index("uq_goal_on_path", "goals")
    op.drop_constraint("ck_pace", "goals", type_="check")
    for table, cols in {"quests": ("in_library", "week_of"), "milestones": ("estimated_minutes",), "goals": ("on_path", "pace", "has_finish"),
                        "players": ("shape_quests", "quiet_lines", "mind_ai", "north_star_later", "north_star_confirmed_at")}.items():
        for col in cols:
            op.drop_column(table, col)
