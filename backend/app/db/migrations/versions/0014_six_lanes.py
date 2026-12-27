"""Six lanes: five lanes → six, additive and reversible (LLD "Migration 0014", decision D71).

    career          → work        money, relationships → unchanged
    workout, health → body        mind, learning       → new, Light, with their starter skills

Nothing is dropped. Every row keeps its five-lane value in origin_* and the rows that merge are archived first,
so the downgrade restores the five-lane state exactly. Moves that change a skill's meaning (Mental Well-being,
Knowledge, Critical Thinking) are only offered: they are rows in lane_suggestions that the Player answers.
Lane progress, levels, development and rank are recomputed by the app's own engine on the next request.

Self-contained on purpose (no app imports) so it never changes when app code does.
"""
from __future__ import annotations

import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None

FIVE = ("money", "career", "relationships", "workout", "health")
SIX = ("body", "mind", "money", "relationships", "work", "learning")
FORWARD = {"career": "work", "workout": "body", "health": "body", "money": "money", "relationships": "relationships"}
# Only for rows made after the upgrade, which have no five-lane origin.
BACKWARD = {"body": "health", "mind": "health", "money": "money", "relationships": "relationships", "work": "career", "learning": "career"}
CATALOGUE_HOME = {"strength": "workout", "endurance": "workout", "mobility": "workout"}   # the rest follow BACKWARD
# Concepts the five-lane app has no place for; an unused one goes on downgrade.
ONLY_SIX = ("sleep", "focus", "digital_balance", "self_discipline", "resilience", "caregiving_home", "service", "creativity",
            "craft_hobbies", "languages")
ORDER = ("dormant", "maintain", "grow", "focus")

# (lane, key, name, private, sensitive) seeded for existing players, all Undiscovered.
NEW_SKILLS = (
    ("body", "sleep", "Sleep", False, False),
    ("mind", "mental_wellbeing", "Mental Well-being", False, True), ("mind", "focus", "Focus", False, False),
    ("mind", "digital_balance", "Digital Balance", False, False), ("mind", "self_discipline", "Self-discipline", False, False),
    ("mind", "resilience", "Resilience", False, False),
    ("work", "caregiving_home", "Caregiving & Home", False, False), ("work", "service", "Service", False, False),
    ("learning", "knowledge", "Knowledge", False, False), ("learning", "critical_thinking", "Critical Thinking", False, False),
    ("learning", "creativity", "Creativity", False, False), ("learning", "craft_hobbies", "Craft & Hobbies", False, False),
    ("learning", "languages", "Languages", False, False),
)
# Offered, never moved silently: five-lane home → (new lane, reason).
REFILE = {
    ("health", "mental_wellbeing"): ("mind", "Mind is the new home for mood, stress and focus."),
    ("career", "knowledge"): ("learning", "Learning is the new home for study and reading."),
    ("career", "critical_thinking"): ("learning", "It sits beside Knowledge in Learning."),
}
CHECKED = ("attribute_settings", "skills", "goals", "quests")
# table → (lane column, origin column)
ROWS = {"skills": ("attribute", "origin_attribute"), "goals": ("attribute", "origin_attribute"),
        "quests": ("attribute", "origin_attribute"), "xp_ledger": ("attribute", "origin_attribute"),
        "planning_decisions": ("attribute", "origin_attribute"), "practice_sessions": ("attribute", "origin_attribute"),
        "quest_builds": ("lane", "origin_lane")}


def merged_body_priority(workout: str | None, health: str | None) -> str:
    present = [p for p in (workout, health) if p]
    return max(present, key=ORDER.index) if present else "maintain"


def _in(col: str, values) -> str:
    return f"{col} IN (" + ",".join(f"'{v}'" for v in values) + ")"


def _case(col: str, mapping: dict[str, str]) -> str:
    return f"CASE {col} " + " ".join(f"WHEN '{a}' THEN '{b}'" for a, b in mapping.items()) + f" ELSE {col} END"


def _archive(c, name: str, sql: str) -> None:
    """Merge one JSON array of rows per player into the archive."""
    c.execute(sa.text(f"""INSERT INTO lane_archive_v1 (player_id, table_name, rows)
        SELECT player_id, '{name}', jsonb_agg(row) FROM ({sql}) s GROUP BY player_id
        ON CONFLICT (player_id, table_name) DO UPDATE SET rows = EXCLUDED.rows, archived_at = now()"""))


def _free_keys(rows: list[dict]) -> None:
    """Keep (player, lane, key) unique: catalogue skills keep their key, a clashing custom one gets its other lane appended."""
    taken: set = set()
    for s in sorted(rows, key=lambda s: (s["is_custom"], str(s["id"]))):
        base, key, n = f"{s['key']}_{s['suffix']}"[:60], s["key"], 1
        while (s["player_id"], s["attribute"], key) in taken:
            key, n = (base if n == 1 else f"{base[:57]}_{n}"), n + 1
        taken.add((s["player_id"], s["attribute"], key))
        s["key"] = key


def upgrade() -> None:
    c = op.get_bind()
    for table in CHECKED:
        op.drop_constraint("ck_attribute", table, type_="check")
    for table in ("quest_builds", "scan_drafts"):
        op.drop_constraint("ck_lane", table, type_="check")

    # 1. provenance, filled before anything is rewritten
    for table, (lane, origin) in ROWS.items():
        op.add_column(table, sa.Column(origin, sa.String(16)))
        c.execute(sa.text(f"UPDATE {table} SET {origin} = {lane}"))
    op.add_column("skills", sa.Column("origin_key", sa.String(60)))
    c.execute(sa.text("UPDATE skills SET origin_key = key"))

    # 2. a second lane on quests, and the one-time explainer
    op.add_column("quests", sa.Column("touches", sa.String(16)))
    op.add_column("players", sa.Column("lanes_upgrade_seen_at", sa.DateTime(timezone=True)))
    c.execute(sa.text("UPDATE players SET lanes_upgrade_seen_at = now() WHERE onboarding_completed_at IS NULL"))

    # 3. new tables
    now = sa.func.now()
    if not sa.inspect(c).has_table("lane_archive_v1"):       # kept by a downgrade
        op.create_table("lane_archive_v1",
            sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("table_name", sa.String(32), primary_key=True),
            sa.Column("rows", JSONB, nullable=False),
            sa.Column("archived_at", sa.DateTime(timezone=True), nullable=False, server_default=now))
    op.create_table("lane_suggestions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(12), nullable=False), sa.Column("attribute", sa.String(16), nullable=False),
        sa.Column("skill_id", UUID(as_uuid=True), sa.ForeignKey("skills.id", ondelete="CASCADE")),
        sa.Column("proposal", JSONB, nullable=False), sa.Column("reason", sa.String(200), nullable=False),
        sa.Column("rule_version", sa.String(24), nullable=False),
        sa.Column("status", sa.String(10), nullable=False, server_default="pending"), sa.Column("snooze_until", sa.Date()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("answered_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("kind IN ('refile','priority')", name="ck_kind"),
        sa.CheckConstraint("status IN ('pending','accepted','dismissed')", name="ck_status"))
    op.create_index("ix_lane_suggestions_player_id", "lane_suggestions", ["player_id"])
    op.create_index("uq_lane_suggestion_pending", "lane_suggestions",
                    ["player_id", "kind", "attribute", sa.text("coalesce(skill_id, '00000000-0000-0000-0000-000000000000')")],
                    unique=True, postgresql_where=sa.text("status = 'pending'"))
    op.create_table("lane_moves",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("player_id", UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill_id", UUID(as_uuid=True), sa.ForeignKey("skills.id", ondelete="SET NULL")),
        sa.Column("from_attribute", sa.String(16), nullable=False), sa.Column("to_attribute", sa.String(16), nullable=False),
        sa.Column("source", sa.String(12), nullable=False), sa.Column("affected", JSONB, nullable=False),
        sa.Column("moved_at", sa.DateTime(timezone=True), nullable=False, server_default=now),
        sa.Column("undone_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("source IN ('refile','player')", name="ck_source"))
    op.create_index("ix_lane_moves_player_id", "lane_moves", ["player_id"])

    # 4. archive what gets merged, then merge the two lanes' strength into one
    _archive(c, "attribute_settings", "SELECT player_id, to_jsonb(t) AS row FROM attribute_settings t")
    _archive(c, "attribute_progress", "SELECT player_id, to_jsonb(t) AS row FROM attribute_progress t")
    _archive(c, "goal_builds", "SELECT player_id, jsonb_build_object('id', id, 'was', also_builds) AS row FROM goals WHERE cardinality(also_builds) > 0")
    old: dict = {}
    for r in c.execute(sa.text("SELECT player_id, attribute, priority FROM attribute_settings")):
        old.setdefault(r.player_id, {})[r.attribute] = r.priority
    c.execute(sa.text("DELETE FROM attribute_settings"))
    back = {r.player_id: {x["attribute"]: x["priority"] for x in r.rows} for r in c.execute(sa.text(
        "SELECT player_id, rows FROM lane_archive_v1 WHERE table_name = 'six_settings'"))}
    settings = []
    for pid, p in old.items():
        six = back.get(pid) or {"body": merged_body_priority(p.get("workout"), p.get("health")), "mind": "maintain",
                                "money": p.get("money", "maintain"), "relationships": p.get("relationships", "maintain"),
                                "work": p.get("career", "maintain"), "learning": "maintain"}
        settings += [{"p": pid, "a": a, "v": six[a]} for a in SIX]
    if settings:
        c.execute(sa.text("INSERT INTO attribute_settings (player_id, attribute, priority) VALUES (:p, :a, :v)"), settings)

    # 5. rename and merge lanes in place
    skills = [dict(r._mapping) for r in c.execute(sa.text("SELECT id, player_id, attribute, key, is_custom FROM skills"))]
    for s in skills:
        s["suffix"], s["attribute"] = s["attribute"], FORWARD[s["attribute"]]
    _free_keys(skills)
    if skills:
        # two steps, so a swap can never trip the unique index halfway
        c.execute(sa.text("UPDATE skills SET key = left(id::text, 60)"))
        c.execute(sa.text("UPDATE skills SET attribute = :attribute, key = :key WHERE id = :id"),
                  [{k: s[k] for k in ("id", "attribute", "key")} for s in skills])
    for table, (lane, _) in ROWS.items():
        if table != "skills":
            c.execute(sa.text(f"UPDATE {table} SET {lane} = {_case(lane, FORWARD)} WHERE {lane} IS NOT NULL"))
    c.execute(sa.text(f"""UPDATE goals g SET also_builds = coalesce((SELECT array_agg(DISTINCT x.v) FROM
        (SELECT {_case("u", FORWARD)} AS v FROM unnest(g.also_builds) u) x WHERE x.v <> g.attribute), '{{}}')::varchar(16)[]
        WHERE cardinality(g.also_builds) > 0"""))
    for a, b in (("career", "work"), ("workout", "body")):
        c.execute(sa.text(f"""UPDATE scan_drafts SET lane = '{b}',
            proposal = replace(proposal::text, '"lane": "{a}"', '"lane": "{b}"')::jsonb WHERE lane = '{a}'"""))

    # 6. a re-upgrade puts back the six-lane values the downgrade kept
    for r in c.execute(sa.text("SELECT player_id, rows FROM lane_archive_v1 WHERE table_name = 'downgrade_v2'")).all():
        for x in r.rows:
            lane, _ = ROWS[x["table"]]
            c.execute(sa.text(f"UPDATE {x['table']} SET {lane} = :v WHERE id = CAST(:id AS "
                              f"{'uuid' if '-' in str(x['id']) else 'bigint'}) AND player_id = :p"), {"v": x["lane"], "id": str(x["id"]), "p": r.player_id})
            if x["table"] == "skills":
                c.execute(sa.text("UPDATE skills SET key = :k WHERE id = CAST(:id AS uuid)"), {"k": x["key"], "id": x["id"]})
            if x.get("touches"):
                c.execute(sa.text("UPDATE quests SET touches = :t WHERE id = CAST(:id AS uuid)"), {"t": x["touches"], "id": x["id"]})
    c.execute(sa.text("DELETE FROM lane_archive_v1 WHERE table_name IN ('downgrade_v2', 'six_settings')"))

    # 7. starter skills for the new lanes. A concept the player already has is never seeded twice.
    have: dict = {}
    for r in c.execute(sa.text("SELECT player_id, attribute, key, is_custom FROM skills")):
        have.setdefault(r.player_id, set()).add(r.key if not r.is_custom else (r.attribute, r.key))
        have[r.player_id].add((r.attribute, r.key))
    seeds = [{"id": uuid.uuid4(), "p": pid, "a": lane, "k": key, "n": name, "priv": priv, "sens": sens}
             for pid in old for lane, key, name, priv, sens in NEW_SKILLS
             if key not in have.get(pid, set()) and (lane, key) not in have.get(pid, set())]
    if seeds:
        c.execute(sa.text("INSERT INTO skills (id, player_id, attribute, key, name, is_private, is_sensitive) "
                          "VALUES (:id, :p, :a, :k, :n, :priv, :sens)"), seeds)

    # 8. moves that change a skill's meaning are offers
    offers = []
    for r in c.execute(sa.text("SELECT id, player_id, attribute, origin_attribute, origin_key FROM skills "
                               "WHERE awakened_at IS NOT NULL AND parent_id IS NULL AND NOT is_custom")):
        hit = REFILE.get((r.origin_attribute, r.origin_key))
        if hit and hit[0] != r.attribute:
            offers.append({"id": uuid.uuid4(), "p": r.player_id, "a": r.attribute, "s": r.id, "to": hit[0], "why": hit[1]})
    if offers:
        c.execute(sa.text("INSERT INTO lane_suggestions (id, player_id, kind, attribute, skill_id, proposal, reason, rule_version) "
                          "VALUES (:id, :p, 'refile', :a, :s, jsonb_build_object('to', CAST(:to AS text)), :why, 'upgrade-0014')"), offers)

    # 9. the app's own engine recomputes levels, development and rank on the next request, as 0002 did
    c.execute(sa.text("DELETE FROM attribute_progress"))
    c.execute(sa.text("UPDATE players SET last_rollover_date = last_rollover_date - 1 WHERE last_rollover_date IS NOT NULL"))

    for table in CHECKED:
        op.create_check_constraint("ck_attribute", table, _in("attribute", SIX))
    op.create_check_constraint("ck_lane", "quest_builds", _in("lane", SIX))
    op.create_check_constraint("ck_lane", "scan_drafts", _in("lane", ("work", "body")))
    op.create_check_constraint("ck_touches", "quests", f"touches IS NULL OR ({_in('touches', SIX)} AND touches <> attribute)")


def downgrade() -> None:
    c = op.get_bind()
    for table in CHECKED:
        op.drop_constraint("ck_attribute", table, type_="check")
    for table in ("quest_builds", "scan_drafts"):
        op.drop_constraint("ck_lane", table, type_="check")
    op.drop_constraint("ck_touches", "quests", type_="check")

    # the skills this release seeded go, unless the player used them (or filed something under them)
    c.execute(sa.text("""DELETE FROM skills s WHERE s.origin_attribute IS NULL AND NOT s.is_custom AND s.awakened_at IS NULL AND s.key = ANY(:only)
        AND s.verified_state = 0 AND s.claimed_state IS NULL
        AND NOT EXISTS (SELECT 1 FROM evidence e WHERE e.skill_id = s.id) AND NOT EXISTS (SELECT 1 FROM quests q WHERE q.skill_id = s.id)
        AND NOT EXISTS (SELECT 1 FROM goals g WHERE g.skill_id = s.id) AND NOT EXISTS (SELECT 1 FROM xp_ledger x WHERE x.skill_id = s.id)
        AND NOT EXISTS (SELECT 1 FROM skills k WHERE k.parent_id = s.id)"""), {"only": list(ONLY_SIX)})

    # five-lane home of every skill: its origin, else its parent's, else the nearest lane
    skills = {r.id: dict(r._mapping) for r in c.execute(sa.text(
        "SELECT id, player_id, attribute, key, is_custom, parent_id, origin_attribute, origin_key FROM skills"))}

    def home(s: dict) -> str:
        if s["origin_attribute"]:
            return s["origin_attribute"]
        if s["parent_id"] in skills:
            return home(skills[s["parent_id"]])
        return BACKWARD[s["attribute"]] if s["is_custom"] else CATALOGUE_HOME.get(s["key"], BACKWARD[s["attribute"]])

    keep: dict = {}           # what a later re-upgrade needs
    def remember(pid, item):  # noqa: E306
        keep.setdefault(pid, []).append(item)

    five = {i: home(s) for i, s in skills.items()}
    rows = []
    for i, s in skills.items():
        new = five[i]
        if FORWARD[new] != s["attribute"] or s["origin_attribute"] is None:
            remember(s["player_id"], {"table": "skills", "id": str(i), "lane": s["attribute"], "key": s["key"]})
        rows.append({"id": i, "player_id": s["player_id"], "attribute": new, "is_custom": s["is_custom"] or s["origin_attribute"] is None,
                     "key": s["origin_key"] or s["key"], "suffix": s["attribute"]})
    _free_keys(rows)
    if rows:
        c.execute(sa.text("UPDATE skills SET key = left(id::text, 60)"))
        c.execute(sa.text("UPDATE skills SET attribute = :attribute, key = :key WHERE id = :id"),
                  [{k: r[k] for k in ("id", "attribute", "key")} for r in rows])

    with_skill = {"goals", "quests", "xp_ledger"}
    for table, (lane, origin) in ROWS.items():
        if table == "skills":
            continue
        extra = ", skill_id" if table in with_skill else ", NULL AS skill_id"
        touch = ", touches" if table == "quests" else ", NULL AS touches"
        updates = []
        for r in c.execute(sa.text(f"SELECT id, player_id, {lane} AS lane, {origin} AS origin{extra}{touch} FROM {table} WHERE {lane} IS NOT NULL")):
            new = r.origin or five.get(r.skill_id) or BACKWARD[r.lane]
            if FORWARD[new] != r.lane or r.touches:
                remember(r.player_id, {"table": table, "id": str(r.id), "lane": r.lane, "touches": r.touches})
            updates.append({"id": r.id, "v": new})
        if updates:
            c.execute(sa.text(f"UPDATE {table} SET {lane} = :v WHERE id = :id"), updates)
    c.execute(sa.text(f"""UPDATE goals g SET also_builds = coalesce((SELECT array_agg(DISTINCT x.v) FROM
        (SELECT {_case("u", BACKWARD)} AS v FROM unnest(g.also_builds) u) x WHERE x.v <> g.attribute), '{{}}')::varchar(16)[]
        WHERE cardinality(g.also_builds) > 0"""))
    for r in c.execute(sa.text("SELECT x->>'id' AS id, x->'was' AS was, g.also_builds AS now, g.attribute FROM lane_archive_v1 a, "
                               "jsonb_array_elements(a.rows) x JOIN goals g ON g.id::text = x->>'id' WHERE a.table_name = 'goal_builds'")).all():
        if set(r.now) == {BACKWARD[FORWARD[v]] for v in r.was} - {r.attribute}:      # unchanged since: the exact five-lane list comes back
            c.execute(sa.text("UPDATE goals SET also_builds = :v WHERE id = CAST(:id AS uuid)"), {"v": r.was, "id": r.id})
    c.execute(sa.text("DELETE FROM lane_archive_v1 WHERE table_name = 'goal_builds'"))
    for a, b in (("work", "career"), ("body", "workout")):
        c.execute(sa.text(f"""UPDATE scan_drafts SET lane = '{b}',
            proposal = replace(proposal::text, '"lane": "{a}"', '"lane": "{b}"')::jsonb WHERE lane = '{a}'"""))

    if keep:
        import json
        c.execute(sa.text("INSERT INTO lane_archive_v1 (player_id, table_name, rows) VALUES (:p, 'downgrade_v2', CAST(:r AS jsonb)) "
                          "ON CONFLICT (player_id, table_name) DO UPDATE SET rows = EXCLUDED.rows, archived_at = now()"),
                  [{"p": p, "r": json.dumps(r)} for p, r in keep.items()])
    _archive(c, "six_settings", "SELECT player_id, jsonb_build_object('attribute', attribute, 'priority', priority) AS row FROM attribute_settings")

    # lane settings and progress come back from the archive; accounts made after the upgrade get the nearest five-lane set
    six = {}
    for r in c.execute(sa.text("SELECT player_id, attribute, priority FROM attribute_settings")):
        six.setdefault(r.player_id, {})[r.attribute] = r.priority
    c.execute(sa.text("DELETE FROM attribute_settings"))
    c.execute(sa.text("""INSERT INTO attribute_settings SELECT (jsonb_populate_record(NULL::attribute_settings, x)).*
        FROM lane_archive_v1 a, jsonb_array_elements(a.rows) x WHERE a.table_name = 'attribute_settings'"""))
    done = {r.player_id for r in c.execute(sa.text("SELECT DISTINCT player_id FROM attribute_settings"))}
    fresh = [{"p": p, "a": a, "v": v} for p, s in six.items() if p not in done for a, v in (
        ("money", s["money"]), ("career", s["work"]), ("relationships", s["relationships"]), ("workout", s["body"]), ("health", s["body"]))]
    if fresh:
        c.execute(sa.text("INSERT INTO attribute_settings (player_id, attribute, priority) VALUES (:p, :a, :v)"), fresh)
    c.execute(sa.text("DELETE FROM attribute_progress"))
    c.execute(sa.text("""INSERT INTO attribute_progress SELECT (jsonb_populate_record(NULL::attribute_progress, x)).*
        FROM lane_archive_v1 a, jsonb_array_elements(a.rows) x WHERE a.table_name = 'attribute_progress'"""))
    c.execute(sa.text("DELETE FROM lane_archive_v1 WHERE table_name IN ('attribute_settings', 'attribute_progress')"))
    # snapshots taken since the upgrade use six-lane keys the old app can't read
    c.execute(sa.text(f"DELETE FROM progress_snapshots WHERE {_in('attribute', ('body', 'mind', 'work', 'learning'))}"))
    c.execute(sa.text("UPDATE players SET last_rollover_date = last_rollover_date - 1 WHERE last_rollover_date IS NOT NULL"))

    op.drop_table("lane_suggestions")
    op.drop_table("lane_moves")
    for table, (_, origin) in ROWS.items():
        op.drop_column(table, origin)
    op.drop_column("skills", "origin_key")
    op.drop_column("quests", "touches")
    op.drop_column("players", "lanes_upgrade_seen_at")
    for table in CHECKED:
        op.create_check_constraint("ck_attribute", table, _in("attribute", FIVE))
    op.create_check_constraint("ck_lane", "quest_builds", _in("lane", FIVE))
    op.create_check_constraint("ck_lane", "scan_drafts", _in("lane", ("career", "workout")))
