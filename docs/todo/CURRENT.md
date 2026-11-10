# Current to-do

**Last reviewed:** 2026-11-10 (Asia/Kolkata)  
**Scope:** documentation and planning; Alpha is frozen.

| Priority | ID | Work | Depends on | Exit evidence | Status |
|---|---|---|---|---|---|
| P0 | `TODO-CLV1-001` | Approve the existing-player policy: reset, explicit migration, or legacy/new coexistence. | Product owner decision | `DEC-CLV1-001` and `DATA-CLV1-001` are published. | done 2026-11-10: map-or-drop migration ([record](../data/CORE_LANES_V1_MIGRATION.md)) |
| P0 | `TODO-CLV1-006` | Run the backend suite (including `test_core_lanes_migration.py`) against Postgres on OLE, then a dry run of migration `0002` on a restored copy of real data. | `TODO-CLV1-001` | Passing test output and before/after row counts in the log. | not started |
| P0 | `TODO-CLV1-002` | Write the versioned five-lane and user-defined-lane data/API contract. | `TODO-CLV1-001` | Contract links from `REQ-CLV1-001` through `003`. | not started |
| P0 | `TODO-CLV1-003` | Specify the quest, completion receipt, XP/coin and inventory ledger rules. | `TODO-CLV1-002` | `DATA-CLV1-003`, deterministic formulas and lifecycle cases published. | not started |
| P0 | `TODO-UX-001` | Approve the Act I activation journey and the first eligible real micro-quest. | `VISION-FIRST-SESSION`; reward policy decision | `REQ-UX-001` to `005` accepted and starter mission policy published. | not started |
| P0 | `TODO-DATA-UX-001` | Approve privacy, retention, consent posture and access boundaries for interaction telemetry. | `DATA-UX-001` | Event catalogue, property allow-list and deletion/export rules approved. | not started |
| P0 | `TODO-SCAN-001` | Approve the Career Scan’s two-step questions, optional-source policy and player-approved Career-to-Money candidate flow. | `VISION-DOMAIN-SCANS`; `DATA-DOMAIN-SCANS-001` | `REQ-SCAN-001` to `003` accepted. | not started |
| P0 | `TODO-SCAN-002` | Obtain clinical, legal and privacy review for Workout readiness/escalation language before collecting health/injury constraints. | `REQ-SCAN-004` | Approved screening boundary, escalation copy and sensitive-data policy. | blocked |
| P1 | `TODO-SCAN-003` | Specify local-first scan drafts, conflict handling, source retention/revocation and model input filtering. | `DATA-DOMAIN-SCANS-001` | `REQ-SCAN-007` and `008` implementation-ready contract. | not started |
| P2 | `TODO-SCAN-004` | Define Career Armor and Training Weapon starter-loadout rules after reward contract approval. | `TODO-CLV1-003`; `REQ-SCAN-006` | Published non-power-bearing item catalogue. | blocked |
| P1 | `TODO-UX-002` | Define a Level 1 → 2 reward formula that cannot be farmed by setup clicks. | `TODO-CLV1-003`; `TODO-UX-001` | `REQ-UX-004` test cases and ledger policy published. | blocked |
| P1 | `TODO-DATA-UX-002` | Define first-session event schema, state validator, rollups and experiment plan. | `TODO-DATA-UX-001` | Implementation-ready data contract and trace links. | blocked |
| P1 | `TODO-CLV1-004` | Create UI acceptance and accessibility test cases for onboarding, Today and completion receipt. | `TODO-CLV1-002`, `003` | Test plan linked to `REQ-CLV1-004`, `005`, `008`. | not started |
| P1 | `TODO-CLV1-005` | Create implementation checklist and rollback plan once contracts are approved. | P0 items | Updated `PLAN-CLV1` with scoped file/migration/test/release evidence. | not started |
| P2 | `TODO-AI-001` | Decide whether AI is optional with deterministic fallback or mandatory for a defined experience. | Product owner decision | `DEC-AI-001` resolves the conflict recorded in the research library. | not started |
| P2 | `TODO-RESEARCH-001` | Decide whether an evidence-rich coding/career wedge is the first validation slice within the five-lane strategy. | Product owner decision | Dated product strategy decision and experiment definition. | not started |
| P2 | `TODO-DOC-001` | Relocate legacy top-level reference documents into their logical directories using Git moves, after link audit. | Documentation owner review | No broken links; Git history preserved. | parked |
| P3 | `TODO-OPS-001` | Complete Alpha read-only baseline audit when production work is explicitly resumed. | Explicit operator authorization | Sanitized audit evidence in operations/logs. | parked |

Core Lanes V1 traceability: [CORE_LANES_V1.md](../traceability/CORE_LANES_V1.md).
