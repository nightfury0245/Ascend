# Couch Life documentation bible

This directory is the durable source of truth for product intent, technical decisions, delivery evidence, and operations. It is for both people and agents: read this file first, then follow the links relevant to the work.

## Operating rules

1. Documentation records the truth as observed or explicitly approved. It does not imply implementation or deployment.
2. Every material proposal gets a stable identifier, owner/status, and links to the decision, implementation work, tests, and release record that support it.
3. Versioned documents are append-only in intent: preserve past decisions, then add a dated superseding record rather than silently rewriting history.
4. Logs never contain passwords, API keys, private keys, raw personal data, database dumps, or full environment files.
5. Alpha is production and is frozen for this documentation pass. This repository has no authority to update it.

## Directory map

| Directory | Purpose | Start here |
|---|---|---|
| [`vision/`](vision/README.md) | Product principles, experience goals, research-backed boundaries | [Product vision](PRODUCT_VISION.md) |
| [`traceability/`](traceability/README.md) | Requirement-to-decision-to-code/test/release mapping | [Core Lanes V1 trace](traceability/CORE_LANES_V1.md) |
| [`versions/`](versions/README.md) | Product/schema/release version records and compatibility statements | [Core Lanes V1 record](versions/CORE_LANES_V1.md) |
| [`implementation/`](implementation/README.md) | Approved plans and delivery checklists; not a record of work merely proposed | [Core Lanes V1 plan](implementation/CORE_LANES_V1.md) |
| [`data/`](data/README.md) | Data contract, retention, migration and provenance records | [Current schema](DATABASE_SCHEMA.md) |
| [`research/`](research/README.md) | Retained source research and its explicit adoption/conflict map | [2026-11 foundation package](research/README.md#2026-11-10-ascend-product-research-and-architecture-package) |
| [`operations/`](operations/README.md) | Host and deployment runbooks, boundaries and incident-ready procedures | [OLE](OLE_OPERATIONS.md) · [Alpha](PRODUCTION_OPERATIONS.md) |
| [`logs/`](logs/README.md) | Dated, append-only decision, validation and operational observations | [2026-11 project log](logs/2026-11.md) |
| [`todo/`](todo/README.md) | One prioritized, traceable backlog | [Current to-do](todo/CURRENT.md) |

## Current design records

- [First-session activation](vision/FIRST_SESSION_ACTIVATION.md): the accountable plan for turning a newly initialized player into someone who takes one clear, real first action.
- [First-session market and pattern research](research/FIRST_SESSION_ACTIVATION_RESEARCH_2026-11-10.md): current product-pattern research and what Couch Life will deliberately not copy.
- [Interaction telemetry contract](data/INTERACTION_TELEMETRY_CONTRACT.md): deterministic, privacy-bounded evidence for understanding what a player saw, clicked and completed.
- [Career and Workout scans](vision/DOMAIN_SCANS.md): short, resumable domain setup paths that give the AI Director usable context without turning onboarding into a life audit.
- [Domain-scan data contract](data/DOMAIN_SCAN_CONTRACT.md): consent, source provenance, safe reuse, autosave and health-information boundaries.
- [Interactive scan UI](vision/INTERACTIVE_SCAN_UI.md): tap-first body, sport and career-route canvases with accessible labelled alternatives.

## Existing reference documents

These remain canonical until a later documentation migration relocates them; do not create competing copies.

| Reference | Subject |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Current system architecture |
| [API_DOCUMENTATION.md](API_DOCUMENTATION.md) | Current API contract |
| [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) | Current persisted data model |
| [DEPLOYMENT.md](DEPLOYMENT.md) | Docker deployment instructions |
| [TESTING.md](TESTING.md) | Test commands and coverage guidance |
| [PRODUCT_VISION.md](PRODUCT_VISION.md) | Approved Couch Life direction and safety boundaries |
| [OLE_OPERATIONS.md](OLE_OPERATIONS.md) | Private OLE host runbook |
| [PRODUCTION_OPERATIONS.md](PRODUCTION_OPERATIONS.md) | Alpha production baseline (frozen) |

## Document identifiers

Use these prefixes in new records:

| Prefix | Meaning | Example |
|---|---|---|
| `VISION-` | Product vision or principle | `VISION-CORE-LANES` |
| `REQ-` | Testable product/technical requirement | `REQ-CLV1-001` |
| `DEC-` | Decision record | `DEC-CLV1-001` |
| `PLAN-` | Implementation plan | `PLAN-CLV1` |
| `DATA-` | Data contract or migration record | `DATA-CLV1-001` |
| `TEST-` | Validation evidence | `TEST-CLV1-001` |
| `REL-` | Release/version record | `REL-CLV1` |
| `LOG-` | Dated observation or event | `LOG-2026-11-10-001` |

Statuses are `draft`, `approved`, `implemented`, `validated`, `released`, `superseded`, or `blocked`. A status must include a date and a link to the evidence that changed it.
