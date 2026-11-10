# Data records

This area governs persisted data semantics, migrations, provenance, retention and deletion—not just table layouts.

The current implementation schema is [DATABASE_SCHEMA.md](../DATABASE_SCHEMA.md). It describes the legacy six-attribute model and must not be read as support for Core Lanes V1.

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
| `DATA-CLV1-001` | Core Lanes V1 player-data transition specification | blocked pending policy decision |
| `DATA-CLV1-002` | User-defined lane ownership and lifecycle contract | not started |
| `DATA-CLV1-003` | Quest/reward/event provenance and ledger contract | not started |
