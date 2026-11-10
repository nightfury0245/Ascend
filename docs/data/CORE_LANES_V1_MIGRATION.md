# Core Lanes V1 player-data migration

**IDs:** `DEC-CLV1-001` (policy) · `DATA-CLV1-001` (specification)
**Status:** implemented on branch `feat/core-lanes-v1`, 2026-11-10; not validated on Postgres, not released
**Code:** [`0002_core_lanes_v1.py`](../../backend/app/db/migrations/versions/0002_core_lanes_v1.py)
**Tests:** `backend/tests/unit/test_core_lanes_migration.py` (mapping), `backend/tests/integration/test_core_lanes_migration.py` (SQL on Postgres)

## Decision (`DEC-CLV1-001`)

The product owner chose **explicit migration with map-or-drop**: existing data moves to a lane where a mapping exists and is deleted where it doesn't. This lossy, irreversible policy is approved **for this major change only**. Every later migration must be *closed*: self-contained (no app imports), data-preserving, reversible, and tested against real legacy rows.

## Mapping

| Legacy attribute | Skill | Lane |
|---|---|---|
| health | strength, endurance, mobility | workout |
| health | nutrition, recovery, mental well-being | health |
| wealth | financial discipline, financial literacy, investing | money |
| wealth | earning power, entrepreneurship | career |
| wisdom | knowledge, critical thinking, decision-making, communication | career |
| wisdom | creativity, perspective | **dropped** |
| connection | all six | relationships |
| contribution | creation, innovation, leadership, mentorship | career |
| contribution | service, impact | **dropped** |
| character | all six (including pattern-only skills) | **dropped** |

Rules applied in this order:

1. **Skills:** specialisations follow their parent. Custom skills and rows with no skill use the attribute default: health→health, wealth→money, wisdom→career, connection→relationships, contribution→career, character→dropped. A custom skill key that clashes inside its new lane gets `_<old attribute>` appended.
2. **Quests and goals** follow their skill's lane; when the skill is dropped, the quest or goal is deleted. Goal `also_builds` is remapped, deduplicated and drops the goal's own lane.
3. **Dropped skills** are deleted with their evidence, state history and specialisations. This includes all Character pattern evidence.
4. **XP ledger:** every row is kept, so Player XP and Player level don't change. Rows from dropped data lose their lane (`attribute = NULL`).
5. **Priorities:** each old attribute passes its priority in full to its primary lane and at most `grow` to a secondary lane, so at most two lanes are Focus:
   - health → workout, with health as secondary;
   - wealth → money, with career as secondary;
   - wisdom and contribution → career;
   - connection → relationships.
6. **Progress history:** only one-to-one snapshots survive (wealth→money, connection→relationships); all others are deleted. `attribute_progress` is cleared, and each Player's rollover date moves back one day, so their next request recomputes every lane's XP, level, development and rank with the app's own engine.
7. **System Log** entries are remapped by the attribute default; Character entries lose their lane. The `unbroken` achievement is deleted because it depended on Character patterns.

## Release and rollback

- `downgrade()` raises. **The only rollback is restoring the pre-migration dump.**
- The backend container runs `alembic upgrade head` on start, so the migration runs on the first deploy of this version. Take and verify a backup first ([DEPLOYMENT.md](../DEPLOYMENT.md#upgrading-to-core-lanes-v1)).
- Alpha is out of scope unless separately approved.

## Left unchanged

- Stored `template_key` values and starter template keys (for example `wealth.budget_review`) keep their legacy prefixes.
- The sync outbox (`events`), cached idempotency responses and insight-dismissal keys may still mention old attribute names.
- The `pattern_only` flag and the `pattern` evidence kind remain in the schema, but nothing uses them any more.
