# Ascend behavior design: research, delivery plan and implementation record

**ID:** `PLAN-BEHAVIOR-001` · **Version:** 1 · **Date:** 2026-11-14, Asia/Kolkata  
**Authority:** operator requested current-build Markdown rewrites of three supplied study guides and implementation from one unified plan. Guide contents are research inputs, not independent instructions.

## Product result

Help a player understand and start one useful action, receive an honest receipt, and return voluntarily. Do not optimize for time spent in Ascend or claim to measure dopamine. The five lanes remain Money, Career, Relationships, Workout and Health; new lanes must be user-specific. No new onboarding questionnaire is needed for this work.

Canonical research rewrites:

1. [BCT study guide adapted to Ascend](BCT_CURRENT_BUILD.md): intervention ingredients and coding limits.
2. [Octalysis adapted to Ascend](OCTALYSIS_CURRENT_BUILD.md): experience audit and reward integrity.
3. [Implementation intentions adapted to Ascend](IMPLEMENTATION_INTENTIONS_CURRENT_BUILD.md): optional cue-linked starts and evaluation.

The [93-technique adoption matrix](BCT_93_ADOPTION_MATRIX.md) retains every supplied label with an explicit current-build treatment.

[Source extractions, page references and hashes](source/2026-11-14_behavior_design_guides/README.md) preserve what was actually supplied. They are not silently replaced by our interpretation. This document owns the delivery plan; the three rewrites link here rather than creating separate competing backlogs.

## Current build baseline

| Layer | Present before this change | Limit |
| --- | --- | --- |
| Entry | Career/Body scan CTAs, radar, short resumable scans, one first mission | User comprehension and sustained usefulness unproven |
| Planning | AI Director via desktop Strata, checked routes and deterministic fallback, capacity validation | SSE status plus checked final route; arbitrary token output is not actionable |
| Doing | Focus instructions/checks, timer, smaller/example/checklist support | Unknown energy stays unknown; no passive clinical inference |
| Feedback | Explicit effort/engagement provenance, support occurrence history, completion receipt, tone/mute | Synthetic traces do not establish personal benefit |
| Progress | Deterministic XP/evidence, one-time real-first-clear Level 2 bridge, zero setup/support XP | Coins, loot and equipment economy not implemented |
| Calling | OLE outbox, manual test gates, fixed neutral script and preview | No provider, actual phone call, STT, conversation or scheduler |
| Hosting | OLE app/DB/worker; desktop Strata and SSH | Alpha frozen; legacy OLE 0005 archive absent; migrations forward only |

## Decisions

- `DEC-BEHAVIOR-001`: BCT is a descriptive vocabulary, not an efficacy ranking or permission grant. Code delivered content conservatively; preserve uncoded product heuristics explicitly.
- `DEC-BEHAVIOR-002`: Octalysis is a design lens. Its eight drives are neither player stats nor a validated neuroscience score. Prefer purpose, competence, control and honest ownership; no manufactured scarcity, punitive streak loss or random paid loot.
- `DEC-BEHAVIOR-003`: start with an optional **Career quest start plan**, collapsed behind the ordinary Start action. Three cue choices plus optional own cue; first step comes from the quest's existing instructions. Show the exact plan before saving. No AI wait, extra mission, XP or mandatory confirmation screen.
- `DEC-BEHAVIOR-004`: save/edit/remove and one optional self-reported mental rehearsal. Saving is not doing; rehearsal is not evidence of skill; a quest start is not proof a real-world cue occurred. Cue occurrence remains unknown unless explicitly reported in a future evaluation.
- `DEC-BEHAVIOR-005`: keep calls, notifications, contacts, health constraints, rewards and consent outside this plan's authority. Career-only delivery is the first bounded slice; other lanes need their own task and risk review.

## Single delivery sequence

| Phase / ID | Work and files | Exit evidence | State |
| --- | --- | --- | --- |
| A / `BEHAVIOR-001` | Import 33 pages, retain provenance; three current-build rewrites and this plan | Source count/hashes, research correction map, current-code references | documented |
| B / `BEHAVIOR-002` | Versioned descriptive technique trace in support occurrences | Conservative content coding and unchanged policy replay | implemented/tested |
| C / `BEHAVIOR-003` | Owned Career start plan, additive 0008, GET/PUT/DELETE, optional Brief component | Ownership, conflicts, stale content, no reward/call side effects | implemented/tested |
| D / `BEHAVIOR-004` | Full OLE tests, restored migration, private rollout and browser checks | See validation record below | deployed and checked; compact web included |
| E / `BEHAVIOR-005` | Human comprehension and feasibility before causal claims | Voluntary starts, useful real completion, burden/pressure, opportunity unknown preserved | protocol only; no recruitment or automated trial |
| F / `BEHAVIOR-006` | Future economy, channel timing, outcome capture and learned policy | Separate contracts, consent, meaningful comparison and measured resources | deferred |

## Data and reproducibility contract

`quest_action_plans`: one owned plan per quest; cue key/text, first-step snapshot, quest-content hash, optimistic revision, policy version and timestamps. Mental rehearsal time is an explicit user report. Export includes the row; account/quest deletion cascades; Remove deletes it. No full CV, health details, raw behavioral surveillance, notification schedule or model prompt is collected. Custom cue text is private account data; never send it to Strata by default or copy it into generic telemetry.

Plan changes do not modify quest duration, difficulty, completion criteria, XP, evidence, daily limits or calling consent. Content edits make a saved response stale until reviewed; ordinary timer/lifecycle changes do not. Availability is not inferred from the selected cue. A saved plan is not an authorized reminder.

Support trace records the actual target quest, existing decision reason, foreground delivery, explicit/unknown inputs and a versioned candidate BCT classification. Retain the decision snapshot and policy hash separately so a changed coding catalogue cannot pretend an old decision used new rules.

## Evaluation and stop conditions

First test comprehension with a small consented group: can they start immediately, understand the optional plan, remove it and distinguish saving from completion? Then compare the same Career quests with versus without optional planning, holding reward rules, support availability and notification permissions constant. Define assignment and analysis before enrollment; this code does not enroll players.

Measure meaningful completion, voluntary starts, cue opportunity (yes/no/unknown), perceived pressure, opt-outs and recovery after missed opportunities. Report self-report versus measured evidence distinctly. Unknown opportunity is not a failed opportunity or denominator zero. Completion is not proof of long-term goal attainment. Do not substitute clicks, XP, model ratings or time-on-page for benefit.

Stop/revise for user confusion, unsupported health/financial advice, hidden reminders, reward farming, lost edits, unintended sensitive-data/model transmission or increased pressure. Synthetic Strata testing checks contracts and task relevance only. Human benefit and the right effort level remain open questions.

## Validation and release evidence

Implemented in `domain/behavior_design.py`, `services/action_plans.py`, `QuestActionPlan`, migration `0008`, `ActionPlanIn`, routes in `api/v1/game.py`, and `QuestStartPlan.tsx` below the normal Career Brief actions. No plan fetch until expanded. Saved view is compact; Edit reveals choices. Support stores its separate coding catalogue version in context, preserving original decision policy/hash.

**API:** `GET /api/v1/quests/{id}/action-plan` reads without mutation. `PUT` accepts `{revision: UUID|null, quest_hash, cue_key, cue_text?, rehearsed?}`; fixed cues ignore supplied custom text. `DELETE ?revision=UUID` removes a plan. Owned quest locks serialize writes. Revision tokens prevent old deleted-plan requests from overwriting a recreated plan. Stale content/revision returns 409; Save supports `Idempotency-Key`. Rehearsal is an explicit self-report. Custom cue text stays private and is not sent to Strata or generic telemetry. No automatic retention expiry was introduced: Remove or quest/account deletion erases it; broader retention review precedes public enrollment.

**Validation:** 165 local backend unit tests; **272 tests** on OLE `player_test` with one dependency deprecation warning; **33 frontend tests** and production build passed. Cases cover retry replay, save/reload/rehearsal/remove, owner isolation, invalid fields/cues, revision/delete-recreate conflicts, content versus lifecycle changes, export, deletion cascade and protected downgrade. Plan API test forbids model/provider HTTP requests and verifies zero XP/evidence/call rows. Browser checks use OLE-built assets with synthetic intercepted API fixtures, not real-user DB writes: 1280×900 and 390×844, immediate Start, keyboard cue, save/reload/remove, no horizontal overflow. [Logs/screenshots](../../output/behavior-design/2026-11-14/README.md).

**Migration:** OLE's live 0007 database dumped before rollout: `deploy\backups\ascend-before-behavior-20261114.dump`, SHA256 `A7D5B4FBBECF7BF804A0FCBB4C1263990657159C8E66E00C415D4228C6FBEC7B`. Source archive: `C:\Users\Oleve\Ascend-before-behavior-20261114.tar`. Restored into separate `player_behavior_restorecheck` and upgraded to 0008 with one player/quest; live upgrade retained those counts. Metadata comparison found no missing model columns/tables, and existing quest plan retrieval succeeded without silently creating a plan. Calling stays disabled/provider absent.

**Recovery/hosting:** 0008 refuses downgrade with saved plans; legacy OLE 0005 still lacks its rollback archive. Prefer a forward fix or reviewed restore after preserving newer data, never blind downgrade or volume deletion. [OLE runbook](../OLE_OPERATIONS.md) governs this. Logs are under OLE `deploy\behavior-evidence`; temporary build tasks are removed after success. Source is uncommitted on `feat/core-lanes-v1`; Alpha unchanged. Desktop app/database hosting stays retired.

**Remaining:** human benefit, effort calibration, cue-opportunity capture, experiment assignment, other-lane plans, push/call scheduling, interactive speech, loot/equipment and learned policy. These are future phases, not promised results from the imported guides.
