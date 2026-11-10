"""Core Lanes V1: six legacy attributes → five lanes (DEC-CLV1-001, DATA-CLV1-001).

One-off, lossy, irreversible migration approved for this major change only.
Data is mapped to a lane where a mapping exists and dropped where it doesn't:

    health        → workout (strength, endurance, mobility) · health (nutrition, recovery, mental well-being)
    wealth        → money (discipline, literacy, investing) · career (earning power, entrepreneurship)
    wisdom        → career; creativity and perspective are dropped
    connection    → relationships
    contribution  → career; service and impact are dropped
    character     → dropped (skills, evidence, quests, goals)

Rows follow their skill's lane; rows without a skill (and custom skills) follow
DEFAULT_LANE. XP already earned stays in the Player total; XP from dropped data
loses its lane. Lane progress, levels, development and rank are recomputed by the
app's own engine: the migration rewinds each Player's rollover by one day.

Self-contained on purpose (no app imports) so it never changes when app code does.
Take a backup first: downgrade is not possible.
"""
from __future__ import annotations

from collections import defaultdict

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

OLD = ("health", "wealth", "wisdom", "connection", "character", "contribution")
LANES = ("money", "career", "relationships", "workout", "health")

# Catalogue skills: (old attribute, key) → lane, None = dropped.
SKILL_LANE: dict[tuple[str, str], str | None] = {
    ("health", "strength"): "workout", ("health", "endurance"): "workout", ("health", "mobility"): "workout",
    ("health", "nutrition"): "health", ("health", "recovery"): "health", ("health", "mental_wellbeing"): "health",
    ("wealth", "financial_discipline"): "money", ("wealth", "financial_literacy"): "money", ("wealth", "investing"): "money",
    ("wealth", "earning_power"): "career", ("wealth", "entrepreneurship"): "career",
    ("wisdom", "knowledge"): "career", ("wisdom", "critical_thinking"): "career", ("wisdom", "decision_making"): "career",
    ("wisdom", "communication"): "career", ("wisdom", "creativity"): None, ("wisdom", "perspective"): None,
    **{("connection", k): "relationships" for k in ("family", "friendship", "intimacy", "empathy", "social_intelligence", "community")},
    **{("character", k): None for k in ("discipline", "integrity", "courage", "resilience", "accountability", "emotional_regulation")},
    ("contribution", "creation"): "career", ("contribution", "innovation"): "career", ("contribution", "leadership"): "career",
    ("contribution", "mentorship"): "career", ("contribution", "service"): None, ("contribution", "impact"): None,
}
# Custom skills and rows without a skill.
DEFAULT_LANE: dict[str, str | None] = {"health": "health", "wealth": "money", "wisdom": "career",
                                       "connection": "relationships", "contribution": "career", "character": None}
# An old priority passes in full to its primary lane and at most "grow" to a secondary one,
# so the two-Focus limit still holds.
PRIMARY = {"health": "workout", "wealth": "money", "wisdom": "career", "connection": "relationships", "contribution": "career"}
SECONDARY = {"health": "health", "wealth": "career"}
PRIORITY_RANK = ("dormant", "maintain", "grow", "focus")


def skill_lanes(skills: list[dict]) -> dict:
    """{skill id: (lane | None, key)}. Specialisations follow their parent; clashing keys get the old attribute appended."""
    by_id = {s["id"]: s for s in skills}

    def lane(s: dict) -> str | None:
        if s["parent_id"] is not None:
            return lane(by_id[s["parent_id"]])
        if not s["is_custom"] and (s["attribute"], s["key"]) in SKILL_LANE:
            return SKILL_LANE[(s["attribute"], s["key"])]
        return DEFAULT_LANE[s["attribute"]]

    out, taken = {}, set()
    for s in sorted(skills, key=lambda s: s["is_custom"]):        # catalogue skills keep their keys
        new, key = lane(s), s["key"]
        if new is not None:
            base, n = f"{key}_{s['attribute']}"[:60], 1
            while (s["player_id"], new, key) in taken:
                key, n = (base if n == 1 else f"{base[:57]}_{n}"), n + 1
            taken.add((s["player_id"], new, key))
        out[s["id"]] = (new, key)
    return out


def row_lane(attribute: str, skill_id, lanes: dict) -> str | None:
    return lanes[skill_id][0] if skill_id is not None else DEFAULT_LANE[attribute]


def lane_priorities(old: dict[str, str]) -> dict[str, str]:
    best = dict.fromkeys(LANES, "dormant")
    for attr, prio in old.items():
        for target, cap in ((PRIMARY.get(attr), "focus"), (SECONDARY.get(attr), "grow")):
            if target:
                p = min(prio, cap, key=PRIORITY_RANK.index)
                best[target] = max(best[target], p, key=PRIORITY_RANK.index)
    return best


def _in(sql: str) -> sa.TextClause:
    return sa.text(sql).bindparams(sa.bindparam("ids", expanding=True))


def _check(values: tuple[str, ...]) -> str:
    return "attribute IN (" + ",".join(f"'{v}'" for v in values) + ")"


def upgrade() -> None:
    c = op.get_bind()
    for table in ("attribute_settings", "skills", "goals", "quests"):
        op.drop_constraint("ck_attribute", table, type_="check")

    lanes = skill_lanes([dict(r._mapping) for r in c.execute(sa.text(
        "SELECT id, player_id, attribute, key, parent_id, is_custom FROM skills"))])
    dropped_skills = [i for i, (lane, _) in lanes.items() if lane is None]

    # Quests and goals follow their skill; the ones that can't be mapped are dropped.
    for table in ("quests", "goals"):
        moves, drops = [], []
        cols = "id, attribute, skill_id" + (", also_builds" if table == "goals" else "")
        for r in c.execute(sa.text(f"SELECT {cols} FROM {table}")):
            lane = row_lane(r.attribute, r.skill_id, lanes)
            if lane is None:
                drops.append(r.id)
            elif table == "goals":
                builds = {DEFAULT_LANE.get(a) for a in r.also_builds} - {None, lane}
                moves.append({"id": r.id, "a": lane, "b": [x for x in LANES if x in builds]})
            else:
                moves.append({"id": r.id, "a": lane})
        if drops:
            c.execute(_in(f"DELETE FROM {table} WHERE id IN :ids"), {"ids": drops})
        if moves:
            extra = ", also_builds = CAST(:b AS varchar(16)[])" if table == "goals" else ""
            c.execute(sa.text(f"UPDATE {table} SET attribute = :a{extra} WHERE id = :id"), moves)

    # XP keeps counting toward the Player; it only loses its lane when the lane is gone.
    ledger = [{"id": r.id, "a": row_lane(r.attribute, r.skill_id, lanes)} for r in c.execute(sa.text(
        "SELECT id, attribute, skill_id FROM xp_ledger WHERE attribute IS NOT NULL"))]
    if ledger:
        c.execute(sa.text("UPDATE xp_ledger SET attribute = :a WHERE id = :id"), ledger)

    if dropped_skills:   # cascades to evidence (incl. Character pattern evidence), state history, specialisations
        c.execute(_in("DELETE FROM skills WHERE id IN :ids"), {"ids": dropped_skills})
    kept = [{"id": i, "a": lane, "k": key} for i, (lane, key) in lanes.items() if lane is not None]
    if kept:
        c.execute(sa.text("UPDATE skills SET attribute = :a, key = :k WHERE id = :id"), kept)

    case = " ".join(f"WHEN '{o}' THEN " + (f"'{n}'" if n else "NULL") for o, n in DEFAULT_LANE.items())
    c.execute(sa.text(f"UPDATE planning_decisions SET attribute = CASE attribute {case} ELSE NULL END "
                      "WHERE attribute IS NOT NULL"))

    old_prios: dict = defaultdict(dict)
    for r in c.execute(sa.text("SELECT player_id, attribute, priority FROM attribute_settings")):
        old_prios[r.player_id][r.attribute] = r.priority
    c.execute(sa.text("DELETE FROM attribute_settings"))
    rows = [{"p": pid, "a": lane, "v": prio} for pid, old in old_prios.items() for lane, prio in lane_priorities(old).items()]
    if rows:
        c.execute(sa.text("INSERT INTO attribute_settings (player_id, attribute, priority) VALUES (:p, :a, :v)"), rows)

    # History only survives where the mapping is one-to-one.
    c.execute(sa.text("DELETE FROM progress_snapshots WHERE attribute NOT IN ('wealth', 'connection')"))
    c.execute(sa.text("UPDATE progress_snapshots SET attribute = CASE attribute WHEN 'wealth' THEN 'money' "
                      "ELSE 'relationships' END"))
    c.execute(sa.text("DELETE FROM attribute_progress"))
    c.execute(sa.text("DELETE FROM achievements WHERE code = 'unbroken'"))      # needed Character patterns
    # Next request re-closes yesterday, which recomputes every lane, level, development score and rank.
    c.execute(sa.text("UPDATE players SET last_rollover_date = last_rollover_date - 1 WHERE last_rollover_date IS NOT NULL"))

    for table in ("attribute_settings", "skills", "goals", "quests"):
        op.create_check_constraint("ck_attribute", table, _check(LANES))


def downgrade() -> None:
    raise NotImplementedError("Core Lanes V1 drops data that can't be mapped back. Restore the pre-migration backup instead.")
