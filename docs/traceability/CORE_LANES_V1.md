# Core Lanes V1 traceability

**Trace ID:** `VISION-CORE-LANES` / `PLAN-CLV1`  
**Status:** draft — documentation and planning only, 2026-11-10  
**Scope boundary:** no page, API, schema, host, or production change is authorized by this record.

## Intent

Couch Life will use five fixed, first-class lanes: **Money, Career, Relationships, Workout, and Health**. Any additional domain is a user-defined lane, scoped to that user and never silently promoted to a global score.

The product intent, reward policy, privacy limits and AI authority boundary are defined in [the product vision](../PRODUCT_VISION.md).

The imported [2026-11 foundation research package](../research/README.md#2026-11-10-ascend-product-research-and-architecture-package) is supporting source material. Its adoption/conflict map is authoritative for this plan: in particular, its proposed mandatory AI Director and coding-first wedge are not adopted by default.

## Requirement map

| ID | Requirement | Decision/data dependency | Implementation evidence | Test/release evidence | Status |
|---|---|---|---|---|---|
| `REQ-CLV1-001` | Show exactly five fixed core lanes with the approved meanings. | `DEC-CLV1-001`; `DATA-CLV1-001` | Branch `feat/core-lanes-v1`: catalogue, API, UI | Unit + frontend tests pass; Postgres suite pending | implemented |
| `REQ-CLV1-002` | Keep Workout and Health distinct: activity/training must not be conflated with recovery/routine. | `DEC-CLV1-001`; lane event model | Legacy health skills split by skill in migration `0002` | Migration tests; Postgres run pending | implemented |
| `REQ-CLV1-003` | Allow future user-defined lanes without changing another user's global model. | User-lane ownership/data contract | Not started | Not started | draft |
| `REQ-CLV1-004` | A quest must show its lane, smallest valid completion, effort band and origin. | Quest/event/reward contracts | Not started | Not started | draft |
| `REQ-CLV1-005` | Completion must create an explainable receipt and immutable reward/event ledger entry. | Reward/event ledger contract | Not started | Not started | draft |
| `REQ-CLV1-006` | AI may propose/explain but cannot write state, award rewards, decide consent or access connectors. | AI authority boundary in product vision | Existing partial gateway; V1 audit not started | Not started | draft |
| `REQ-CLV1-007` | Existing player data must have an explicit migration, reset, or coexistence policy before a five-lane release. | `DATA-CLV1-001` | Map-or-drop migration `0002` | Migration tests; Postgres run pending | implemented |
| `REQ-CLV1-008` | Respect reduced motion, sound-off, touch and keyboard use in the completion loop. | Accessibility acceptance criteria | Not started | Not started | draft |

## Current contract conflict

The application currently persists and exposes six legacy attributes: `health`, `wealth`, `wisdom`, `connection`, `character`, and `contribution`. The target model cannot be honestly represented as a pure label change:

| Target lane | Closest legacy data | Why automatic conversion is unsafe |
|---|---|---|
| Money | `wealth` | Semantics are close but still require a documented contract check. |
| Career | `wisdom`, `character`, `contribution` | No single source; combining them would invent meaning. |
| Relationships | `connection` | Semantics are close but require a documented contract check. |
| Workout | `health` | Legacy health does not distinguish activity/training. |
| Health | `health` | Splitting one legacy value into two would fabricate data. |

Therefore a visual rewrite must not claim the new lanes are backed by existing data until `DATA-CLV1-001` is approved and validated.

## Required links before implementation begins

- [ ] An explicit policy for existing player data: reset, migration, or legacy/new coexistence.
- [ ] A versioned lane catalogue and definitions.
- [ ] Event, quest, reward and user-defined-lane data contracts.
- [ ] API compatibility/deprecation plan.
- [ ] UI acceptance criteria and accessibility test plan.
- [ ] Release/rollback plan that keeps Alpha out of scope unless separately approved.
