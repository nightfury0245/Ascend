# Couch Life documentation bible

**Start here (owner):** [Ascend MVP owner's guide](MVP.md): what is live, how to use it, how to run it.

**Current chat scope —2026-11-16:** operator requested **documentation only for now**. This conversation maintains records, research and plans; implementation/deployment/runtime work is not being continued. Completed release evidence below remains historical fact, and backlog items remain proposals until implementation is explicitly resumed. See [agent instructions](../AGENTS.md).

**Deployed public site —2026-11-16:** [New Ascend /play](https://ascend.tdklab.online/play/) uses Alpha frontend → OLE private backend/data/speech → desktop Strata, through the **same existing Cloudflare tunnel/hostname**. Original root site/data remain separate on Alpha. [Deployment/access/rollback](operations/PUBLIC_SIDE_BY_SIDE.md), [canonical infrastructure map](operations/INFRASTRUCTURE.md). Public signup/CSRF/CV/Strata/speech-readiness smoke passed; no quest redesign or native background calling is implied. Earlier dated pending-cutover/hostname proposals below are historical.

Latest network/access work (2026-11-16): [Alpha direct cable, SSH/sudo and DNS recovery](operations/LINUX_LAN_TESTER_HOST.md). Wired DNS/HTTPS and connection reactivation validated; desktop stays Wi-Fi upstream, temporary installer closed. Existing Alpha app/data preserved; public tester rollout and reboot/upstream-outage checks remain separate.

Latest phone check: [native audio fixes and operator-requested demo](implementation/PHONE_VOICE_TEST_2026-11-15.md). Redmi signed into Ascend Voice Demo; both APKs0.2.2,47frontend tests. Capture/playback lifecycle checked; clean-phrase recognition and native background calling remain unverified/pending.

**Current voice direction — 2026-11-15:** [Internet calling in A/personal app](implementation/INTERNET_CALLING_2026-11-15.md), schema0011. Twilio setup canceled; PSTN worker retired. Foreground speech uses OLE and Strata, no provider account/phone number required. Background ringing and physical-device audio verification remain separate milestones. Prior provider-gate statements below concern the retired telephone route.

**Current direction — 2026-11-15:** [Ascend A active / B archived](operations/ASCEND_A_CONSOLIDATION.md). Useful B features/learnings are in A; original A data preserved. B stopped/restart-disabled, old URLs redirect to A. [Loop guidance](vision/ASCEND_A_LOOP.md), [archive](archive/ASCEND_B_2026-11-15.md). Earlier A/B statements are historical; Alpha remains untouched.

Earlier release (before A consolidation, 2026-11-15): [Daily five / schema 0010](implementation/DAILY_FIVE_2026-11-15.md), then deployed OLE main/B: five-question games, checked Strata assembly, capped server rewards and CV-first entry. [Repository/license audit](research/GAME_TEMPLATE_REUSE_2026-11-15.md). A's freeze was subsequently lifted for consolidation; Alpha remains frozen.

Latest OLE release: [signup, phone linking and fresh-account retest](implementation/SIGNUP_PHONE_RETEST_2026-11-14.md), schema 0009. Main operator account backed up/reset at their request, with no replacement account seeded. Fresh signup is ready; comparison B retains separate synthetic data. No provider/OTP/live calling is implied by phone linking.

This directory is the durable source of truth for product intent, technical decisions, delivery evidence, and operations. It is for both people and agents: read this file first, then follow the links relevant to the work.

Current operations: [desktop hypervisor mitigation and automatic standby](operations/DESKTOP_STANDBY_AND_HYPERVISOR.md), 2026-11-14. Desktop feature/boot changes require a restart and postboot verification; OLE's virtualization/app/database hosting is retained. Strata and private forwards are restored with normal-user logon recovery. Live phone calling still needs a provider.

Android development install: [phone build, installation and reconnect runbook](../mobile/android/README.md). Ascend is installed and renders sign-in on the operator's Redmi K50i and Pixel 6a; current access uses desktop ADB/SSH forwarding to OLE. Independent HTTPS/mobile-data use and native phone integrations remain pending.

Latest research-to-build authority: [unified behavior design](research/BEHAVIOR_DESIGN_UNIFIED.md). It contains three current-build research rewrites, all 93 technique treatments, the staged plan and actual delivery evidence. First slice: optional Career start plans and support coding traces, OLE schema 0008. Broader economy/voice/research-efficacy work remains explicitly pending.

Calling baseline: [pilot and hosting](implementation/CALLING_PILOT_2026-11-14.md), [version record](versions/OLE_VOICE_PILOT_2026-11-14.md) and [runbook](OLE_OPERATIONS.md) (2026-11-14). App, PostgreSQL and calling worker run on OLE; desktop hosts Strata. Live calls remain disabled without a provider. Alpha is unchanged. The later behavior-design release adds schema 0008.

Latest activation implementation: [first real mission reward, home screen and recovery policy](data/FIRST_CLEAR_REWARD_POLICY.md) (2026-11-14; source deployed to OLE, separate historical-award correction not run).

Historical release findings: [Strata and engagement-loop evaluation](research/STRATA_ENGAGEMENT_EVALUATION_2026-11-14.md) — 129 model requests and 130 deterministic probes. Focus instructions, capacity guards and targeted fallback/support were subsequently implemented; remaining semantic quality, effort calibration and human benefit questions are tracked in the current unified plan/backlog.

Adaptive support: [current implementation](implementation/ADAPTIVE_SUPPORT_2026-11-14.md), [integration results and raw outputs](research/ADAPTIVE_SUPPORT_INTEGRATION_RESULTS_2026-11-14.md), [research](research/JITAI_RESEARCH_AND_LOCAL_TRIAL_2026-11-14.md), and [requirement mapping](traceability/JITAI.md). Source deployed to OLE with migration 0006; Alpha unchanged. Human benefit and learned efficacy are unproven. Historical local-preview records are superseded by the OLE runbook.

## Operating rules

1. Documentation records the truth as observed or explicitly approved. It does not imply implementation or deployment.
2. Every material proposal gets a stable identifier, owner/status, and links to the decision, implementation work, tests, and release record that support it.
3. Versioned documents are append-only in intent: preserve past decisions, then add a dated superseding record rather than silently rewriting history.
4. Logs never contain passwords, API keys, private keys, raw personal data, database dumps, or full environment files.
5. Alpha hosts both the preserved root site and new `/play/` frontend. OLE owns the new public app's independent DB/backend. Preserve all existing accounts/volumes and scoped routes; use the canonical infrastructure map and exact project runbooks before operational changes.

## Directory map

| Directory | Purpose | Start here |
|---|---|---|
| [`vision/`](vision/README.md) | Product principles, experience goals, research-backed boundaries | [Product vision](PRODUCT_VISION.md) |
| [`traceability/`](traceability/README.md) | Requirement-to-decision-to-code/test/release mapping | [Core Lanes V1 trace](traceability/CORE_LANES_V1.md) |
| [`versions/`](versions/README.md) | Product/schema/release version records and compatibility statements | [Core Lanes V1 record](versions/CORE_LANES_V1.md) |
| [`implementation/`](implementation/README.md) | Approved plans and delivery checklists; not a record of work merely proposed | [Core Lanes V1 plan](implementation/CORE_LANES_V1.md) |
| [`data/`](data/README.md) | Data contract, retention, migration and provenance records | [Current schema](DATABASE_SCHEMA.md) |
| [`research/`](research/README.md) | Retained source research and its explicit adoption/conflict map | [2026-11 foundation package](research/README.md#2026-11-10-ascend-product-research-and-architecture-package) |
| [`operations/`](operations/README.md) | Host and deployment runbooks, boundaries and incident-ready procedures | [Infrastructure map](operations/INFRASTRUCTURE.md) · [OLE](OLE_OPERATIONS.md) · [Alpha](PRODUCTION_OPERATIONS.md) |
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
