# Data records

Daily practice schema 0010, owned answer history, export redaction, reward cap and deletion contract: [GAMES-001](../implementation/DAILY_FIVE_2026-11-15.md).

Latest addition: optional private Career start plans, migration 0008, documented in [schema](../DATABASE_SCHEMA.md#optional-career-start-plan-migration-0008) and the [unified research-to-build contract](../research/BEHAVIOR_DESIGN_UNIFIED.md). Save/rehearsal is preparation, not evidence or notification consent.

This area governs persisted data semantics, migrations, provenance, retention and deletion—not just table layouts.

The current implementation schema is [DATABASE_SCHEMA.md](../DATABASE_SCHEMA.md). On branch `feat/core-lanes-v1` it stores the five Core Lanes; see the migration record below.

Every data change must define:

- owner, purpose and lawful/product boundary;
- source/provenance and consent reference where relevant;
- schema/API version and validation rules;
- retention, export and deletion behavior;
- migration and rollback steps;
- test fixtures that contain no real user data.

## Planned records

| ID | Record | Status |
|---|---|---|
| `DATA-CLV1-001` | [Core Lanes V1 player-data migration](CORE_LANES_V1_MIGRATION.md) | implemented on branch, 2026-11-10; Postgres validation pending |
| `DATA-CLV1-002` | User-defined lane ownership and lifecycle contract | not started |
| `DATA-CLV1-003` | Quest/reward/event provenance and ledger contract | not started |
