# Core Lanes V1 version record

**Release ID:** `REL-CLV1`  
**Status:** draft; not released; 2026-11-10  
**Git status:** no implementation commit is associated with this record.

## Definition

Core Lanes V1 is the planned product-model version that replaces the legacy six-attribute experience with five fixed lanes: Money, Career, Relationships, Workout and Health. It also establishes user-defined lanes as private extensions rather than global attributes.

## Compatibility statement

This is a breaking conceptual and likely persisted-data change. The current API/database/UI contract is based on six attributes, so Core Lanes V1 is **not compatible by assumption**.

No compatibility approach has been approved yet:

| Option | Meaning | Status |
|---|---|---|
| Reset | New Core Lanes V1 profiles begin without converted legacy progress. | undecided |
| Explicit migration | Preserve selected legacy information through documented, reviewable transformations. | undecided |
| Coexistence | Preserve legacy profiles while new profiles use Core Lanes V1. | undecided |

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
