# Current to-do

**Last reviewed:** 2026-11-10 (Asia/Kolkata)  
**Scope:** documentation and planning; Alpha is frozen.

| Priority | ID | Work | Depends on | Exit evidence | Status |
|---|---|---|---|---|---|
| P0 | `TODO-CLV1-001` | Approve the existing-player policy: reset, explicit migration, or legacy/new coexistence. | Product owner decision | `DEC-CLV1-001` and `DATA-CLV1-001` are published. | done 2026-11-10: map-or-drop migration ([record](../data/CORE_LANES_V1_MIGRATION.md)) |
| P0 | `TODO-CLV1-006` | Run the backend suite (including `test_core_lanes_migration.py`) against Postgres on OLE, then a dry run of migration `0002` on a restored copy of real data. | `TODO-CLV1-001` | Passing test output and before/after row counts in the log. | not started |
| P0 | `TODO-CLV1-002` | Write the versioned five-lane and user-defined-lane data/API contract. | `TODO-CLV1-001` | Contract links from `REQ-CLV1-001` through `003`. | not started |
| P0 | `TODO-CLV1-003` | Specify the quest, completion receipt, XP/coin and inventory ledger rules. | `TODO-CLV1-002` | `DATA-CLV1-003`, deterministic formulas and lifecycle cases published. | not started |
| P1 | `TODO-CLV1-004` | Create UI acceptance and accessibility test cases for onboarding, Today and completion receipt. | `TODO-CLV1-002`, `003` | Test plan linked to `REQ-CLV1-004`, `005`, `008`. | not started |
| P1 | `TODO-CLV1-005` | Create implementation checklist and rollback plan once contracts are approved. | P0 items | Updated `PLAN-CLV1` with scoped file/migration/test/release evidence. | not started |
| P2 | `TODO-AI-001` | Decide whether AI is optional with deterministic fallback or mandatory for a defined experience. | Product owner decision | `DEC-AI-001` resolves the conflict recorded in the research library. | not started |
| P2 | `TODO-RESEARCH-001` | Decide whether an evidence-rich coding/career wedge is the first validation slice within the five-lane strategy. | Product owner decision | Dated product strategy decision and experiment definition. | not started |
| P2 | `TODO-DOC-001` | Relocate legacy top-level reference documents into their logical directories using Git moves, after link audit. | Documentation owner review | No broken links; Git history preserved. | parked |
| P3 | `TODO-OPS-001` | Complete Alpha read-only baseline audit when production work is explicitly resumed. | Explicit operator authorization | Sanitized audit evidence in operations/logs. | parked |

Core Lanes V1 traceability: [CORE_LANES_V1.md](../traceability/CORE_LANES_V1.md).
