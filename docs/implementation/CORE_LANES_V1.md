# Core Lanes V1 implementation plan

**Plan ID:** `PLAN-CLV1`  
**Status:** draft — no implementation authorized in this documentation-only chat  
**Depends on:** `DEC-CLV1-001`, `DATA-CLV1-001`, and `REQ-CLV1-007`

## Objective

Deliver a truthful Couch Life experience organized around Money, Career, Relationships, Workout and Health, with user-defined lanes as a separate owned extension. The reworked pages must only display lane progress that the persisted data model can support.

## Why this is not a frontend-only task

The current system treats its six attributes as shared domain values across database constraints, API types, planning/catalogue rules, progression, frontend types and tests. Renaming visible labels would misrepresent stored data, especially when one legacy `health` value is split into Workout and Health and Career has no one-to-one legacy source.

## Delivery sequence

1. **Approve the data policy.** Choose reset, explicit migration, or coexistence for existing players. Record `DEC-CLV1-001` and `DATA-CLV1-001`.
2. **Specify contracts.** Version the lane catalogue, user-defined-lane model, event/quest/reward ledger, API compatibility and deprecation behavior.
3. **Build the deterministic core.** Implement schema/migrations and deterministic validation before new UI claims are shown. Preserve provenance and explainability.
4. **Rework the experience.** Update onboarding, Today/quest, lane overview, completion receipt and reward/loadout views against the approved contract; do not add connectors or AI authority.
5. **Validate end to end.** Add migration, contract, lifecycle, accessibility, responsive and reward-receipt tests. Validate a clean profile and every approved legacy-data path.
6. **Release deliberately.** Record build/commit, migration revision, test evidence, feature flag/default, rollback path and a separate explicit decision for any environment. Alpha stays untouched unless later approved.

## First-page acceptance criteria (for later implementation)

- A new player can select one or two of the five lanes and understand the selection in under 90 seconds.
- Today presents one primary, reachable quest and up to two alternatives; each has a lane, effort band, smallest valid completion and origin.
- Completion offers honest outcomes: completed, partial, rescheduled, skipped or recovery.
- A receipt gives the specific XP/coin/lane result and the reason; effects respect reduced-motion and sound settings.
- The view is usable at 390 px wide and by keyboard.
- No screen presents a legacy value as if it were a new lane.

## Known implementation surfaces (inventory, not authorization)

| Surface | Current responsibility | V1 concern |
|---|---|---|
| `backend/app/domain/` | Attribute enums, catalogue, planning and progression | Replace/version lane contract and rule inputs. |
| `backend/app/db/` and Alembic migrations | Attribute persistence and constraints | Specify a reversible, tested data policy. |
| API schemas/services | Player/attribute/quest payloads | Maintain or deliberately version client compatibility. |
| `frontend/src/` | Onboarding, dashboard, quest/reward and type rendering | Render only the approved lane contract. |
| `backend/tests/`, frontend tests, `e2e/` | Current six-attribute assertions | Add tests for new lanes and all transition paths. |

## Completion evidence

No checklist item is complete yet. Evidence will be linked here once implementation is explicitly approved.
