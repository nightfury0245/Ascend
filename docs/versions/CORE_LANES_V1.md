# Core Lanes V1 version record

**Release ID:** `REL-CLV1`  
**Status:** draft; not released; 2026-11-10  
**Git status:** implemented on branch `feat/core-lanes-v1` (not merged, not released).

## Definition

Core Lanes V1 is the planned product-model version that replaces the legacy six-attribute experience with five fixed lanes: Money, Career, Relationships, Workout and Health. It also establishes user-defined lanes as private extensions rather than global attributes.

## Compatibility statement

This is a breaking conceptual and likely persisted-data change. The current API/database/UI contract is based on six attributes, so Core Lanes V1 is **not compatible by assumption**.

Approved 2026-11-10 (`DEC-CLV1-001`): **explicit migration, map-or-drop**. See [DATA-CLV1-001](../data/CORE_LANES_V1_MIGRATION.md).

| Option | Meaning | Status |
|---|---|---|
| Reset | New Core Lanes V1 profiles begin without converted legacy progress. | rejected |
| Explicit migration | Preserve selected legacy information through documented, reviewable transformations. | **chosen** (map-or-drop) |
| Coexistence | Preserve legacy profiles while new profiles use Core Lanes V1. | rejected |

Automatic conversion is prohibited until an owner approves one option and a data migration specification (`DATA-CLV1-001`) includes reversibility, user communication, validation and rollback.

## Scope

- Five fixed lane catalogue and user-defined-lane boundary.
- Quest/reward/receipt experience planned against those lanes.
- Versioned data/API/test/release work required to make the experience truthful.

## Explicit non-scope

- Any Alpha production update.
- Reading contacts, message bodies, call logs, notifications or keystrokes.
- Financial credentials, medical judgement, relationship scoring or AI-controlled rewards.
- Unreviewed Strata/OLE network exposure.

## Links

- [Vision](../PRODUCT_VISION.md)
- [Traceability](../traceability/CORE_LANES_V1.md)
- [Implementation plan](../implementation/CORE_LANES_V1.md)
- [Current to-do](../todo/CURRENT.md)
