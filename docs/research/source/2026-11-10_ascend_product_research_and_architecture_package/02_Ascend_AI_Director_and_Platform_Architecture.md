---
source_file: 02_Ascend_AI_Director_and_Platform_Architecture.docx
source_package: Ascend Product Research and Architecture Package
source_date: 2026-11-10
source_archive_sha256: 59813E5F6FA5F7BF3A342B509AC2E43FC1A82F754C0B856A35C5271150C72E6B
conversion: imported Word source converted to Markdown; tables preserved as Markdown where applicable
---

ASCEND / SYSTEM DESIGN

# Ascend \| AI Director & Platform Architecture

A modular decision system for planning, measuring, coaching, and game progression.

10 November 2026 • Version 1.0 • Concept and design specification

SCOPE NOTE These documents describe the founder’s intended Ascend concept and independently researched market/technology evidence. The live website was accessible, but its interactive application could not be audited from publicly readable content. Features listed as proposed are not claimed to be shipped.

## Executive architecture summary

The Director is a high-level agent orchestrator, not the sole authority for measurements, scoring or policy. Deterministic services should calculate schedules, rewards, permissions and evidence outcomes. Domain evaluators assess code, physical activity and daily chores. The Director maintains an evolving model of user-selected goals and observations.

ARCHITECTURE INVARIANT No single language model response may directly grant verified mastery or bypass evidence policy. Every progression event must have an auditable, typed justification.

## 1. Logical service map

| Layer | Service | Responsibility |
| --- | --- | --- |
| Experience | Quest UI, avatar, in-app voice | Show missions, progress and coaching; receive consent |
| Orchestration | AI Director | Plan, ask, explain, sequence tools, propose changes |
| Goal intelligence | Goal compiler / dependency graph | Decompose goals and determine prerequisites |
| Adaptation | Difficulty and scheduling policies | Choose challenge, time and recovery branch |
| Verification | Proof-of-Action gateway | Normalize evidence and apply confidence limits |
| Domain modules | Coding, workouts, household routines | Specialized evaluators |
| Progression | XP ledger / mastery / ranks | Atomic reward grants and coherent unlocks |
| Data / trust | Profiles, consent, audit events, retention | User control, history and privacy |

## 2. End-to-end decision loop

1. User expresses a goal, optionally accepts a baseline test and grants narrowly scoped permissions.

2. Goal compiler creates milestones and prerequisite edges, preserving user edits.

3. Director requests candidate quests; scheduler considers availability, fatigue signals supplied by user, and recent outcomes.

4. User acts; a domain evaluator returns an evidence report with confidence and limitations.

5. Progression engine emits XP and updates mastery only if the corresponding evidence policy passes.

6. Adaptation controller updates observed success/difficulty trends.

7. Director explains the result and proposes tomorrow’s next mission; user may override.

## 3. Domain model and persisted state

| Entity | Essential fields |
| --- | --- |
| Goal | id, owner, description, target outcome, status, priority, target window |
| Skill | id, domain, prerequisites, assessment rubric, mastery estimate + uncertainty |
| Quest | id, parent_goal, user_created, recurrence, difficulty, expected effort, evidence_policy |
| Attempt | quest_id, started_at, ended_at, claimed outcome, evaluator_result, context |
| Evidence | type, provenance, task_id, metadata, confidence, retention expiry |
| MasteryEvent | domain, skill, evidence_id, estimated delta, evaluator_version |
| RewardEvent | XP delta, rank unlock, source attempt, idempotency key, rationale |
| Consent | purpose, scope, granted_at, revoked_at, retention settings |
| Intervention | trigger, consent, questions, user reply, chosen plan change |

## 4. Goal compiler and skill graph

Represent a goal as a directed acyclic graph of measurable subskills where possible. Each node has a target behavior and observable acceptance criterion. The compiler uses the LLM for semantic decomposition, then a validator checks for cycles, impossible deadlines, missing prerequisites, privacy-sensitive requirements, and unsupported evidence modalities.

Example: “Build an AI coding assistant” → Python basics → HTTP API → tool integration → error handling → deployed project → final demonstration. An explicit “user-added task” branch runs parallel and does not need to attach to a long-term skill milestone.

## 5. Adaptive difficulty algorithms

Phase 0: transparent rule engine. An example policy is to select a quest where predicted user success lies in a configurable “challenging but feasible” band. Do not hard-code a universal target; evaluate it for each domain and population. Repeated misses increase uncertainty and trigger clarification, not automatic assumptions about user character.

Phase 1: Bayesian knowledge tracing for specific learning skills. This models a probability of knowing a skill based on test attempts, updating uncertainty with successes and failures. Corbett and Anderson’s research provides the foundation. [T9]

Phase 2: a contextual bandit can choose among mission formats (text, guided coding, microtask) after collecting sufficient unbiased outcomes. The optimization target must prioritize validated progress, with engagement as a secondary constraint to avoid maximizing addiction or notifications.

### 5.1 Illustrative decision utility

quest_utility = expected_goal_progress + autonomy_weight × user_preference + feasibility_weight × schedule_fit − overload_penalty − evidence_burden − risk_penalty. All terms are domain-calibrated, versioned, logged, and subject to user override. This is a design template, not a learned formula yet.

## 6. Evidence confidence contract

| Evidence label | Meaning | Reward policy |
| --- | --- | --- |
| Verified | Policy-specific test passed with adequate provenance | Eligible for mastery/rank if domain rubric passes |
| Supported | Evidence is plausible but inconclusive | XP and perhaps provisional progress; no strong claims |
| Self-reported | User explicitly confirms completion | Habit/participation XP; transparent label |
| Needs retry | Insufficient visibility / ambiguity | Request alternative or retry, no moral judgment |
| Rejected: replay | Clear prior identical or replayed proof | Do not count this evidence; easy appeal |

Use separate fields for provenance_confidence, visual_state_confidence, action_confidence, and mastery_confidence. A single numeric “truth score” would hide uncertainty and produce indefensible decisions.

## 7. Failure recovery and voice escalation

A recovery workflow should trigger from patterns such as three skips of the same mission, repeated tests with no improvement, or user-initiated help. These are configurable examples, not universal thresholds. The Director asks one or two diagnostic questions, branches by user response, offers two feasible alternatives, and records only the relevant consented context.

| State | Action | Safeguard |
| --- | --- | --- |
| Observed trouble | Generate non-judgmental insight | No speculation about diagnosis/motivation |
| Invite check-in | Offer optional text/voice discussion | User may dismiss |
| Diagnose with user | Ask about knowledge, time, interest, resources | No sensitive inference without user disclosure |
| Co-plan | Propose easier/different quest | User approves change |
| Follow up | Measure whether plan helped | Cooldown and stop conditions |

Outbound calls should be a separately consented feature with time windows, rate limits, and manual “stop calling me”. Do not implement autonomous unsolicited calls as a default.

## 8. Domain evaluator modules

### 8.1 Programming evaluator

Deploy ephemeral sandboxed executions with CPU/memory/time limits, no network by default, language allowlists, hidden tests, plagiarism-reuse checks where relevant, and a structured feedback rubric. User code is untrusted input. Scoring should distinguish correctness, explanation, independent retry and integration across skills.

### 8.2 Physical activity evaluator

Use on-device pose landmarks for supported movements, motion phase segmentation and calibrated joint-angle heuristics. Google MediaPipe supplies 33 body landmarks. Assess only what the camera geometry can support; provide manual fallbacks and avoid injury-risk claims. [T1]

### 8.3 Household routine evaluator

A lightweight live camera gateway computes file integrity hash, near-duplicate fingerprints, task-specific segmentation/semantic features, and evidence policy. For water intake, only the visible glass can be checked, not whether the person drank. For watering plants, prefer opt-in short motion capture over static images if stronger validation is sought.

## 9. Mobile, storage and AI deployment options

| Workload | Default placement | Rationale |
| --- | --- | --- |
| Camera fingerprint and basic pose | On-device where supported | Privacy, latency and predictable inference costs |
| LLM goal compilation / coaching | Server-side or private model endpoint | Tool orchestration and adaptable models |
| Quest schedule / reward ledger | Deterministic backend | Consistency and auditability |
| Code grader | Sandboxed isolated worker | Security boundaries |
| Photo archival | Off by default / short-lived opt-in | Data minimization |
| Steps integration | Permissioned platform APIs | Avoid rebuilding hardware collection |

## 10. API sketches

POST /v1/goals/compile {goal_text, context, consent_scope} → {goal_graph, proposed_quests, rationale, user_confirmation_required}

POST /v1/quest-attempts/{id}/evidence {capture_session_id, evidence_type, encrypted_payload_or_features} → {status, provenance, observed_fact, limitations, confidence_components}

POST /v1/quest-attempts/{id}/complete {evidence_id, user_ack} → {xp_event, mastery_event_or_null, next_recommendation}

POST /v1/director/replan {goal_id, trigger, user_feedback} → {options, impact_summary, consent_needed}

## 11. Privacy, safety, and failure modes

Default camera processing to device-local; store only task-linked evidence metadata where sufficient.

Make all photo/video collection opt-in and explain why a capture is requested before opening camera.

Encrypt transport and storage; separate personally identifying data from inference results.

Maintain retention controls, deletion flow, export, and an audit trail of what was inferred.

Treat Health Connect and HealthKit as permissioned, revocable sources; never require them for every goal. [T2][T3]

Mitigate prompt-injection in user-submitted task names, code output, images and retrieved content; never let those inputs alter reward policy or system tools.

Implement human-visible reasons for errors and a fallback path to self-report or manual review.

Avoid claiming medical diagnosis, exercise safety certification or proven identity from hobby-grade camera models.

## 12. Cost and observability model

Measure tokens per plan, inference minutes per voice check-in, CPU/GPU time for code assessment, per-capture vision time, photo-retention cost, notifications, and support interventions. Cache stable quest templates but keep personalized decisions contextual. Use local lightweight verification first; call large vision/LLM models only on uncertain cases with consent.

| Operational signal | Alert / reason |
| --- | --- |
| Proof fallback and rejection rates | Evidence policy too demanding or inaccurate |
| Average cost / D7 retained user | Unit economics of ongoing coaching |
| LLM tool-call errors | Director reliability |
| Unauthorized data access audit | Privacy/security |
| Reward ledger inconsistencies | Double-counting or exploitation |
| Quest replan success by cohort | Whether adaptation actually helps |

## 13. Recommended implementation sequence

1. Implement event schema, quest and reward ledgers, user consent model.

2. Ship plain-language goal compiler + editable graph + daily candidate quests.

3. Build coding evaluator and deterministic mastery rubric.

4. Add custom recurring tasks, self-report and image capture with SHA+perceptual duplicate checks.

5. Pilot scene-specific proof on a small chore dataset; add confidence tiers and appeals.

6. Add deterministic recovery triggers, chat coaching, then optional in-app voice.

7. Integrate pose and steps, evaluate device accuracy, then consider learning-based quest allocation.

## Sources and traceability

Sources are included for reproducibility. Product features are based on public descriptions and may change; store thresholds are cumulative downloads, not active users. Claims and estimates are labeled as such.

[T1] MediaPipe Pose Landmarker (33 landmark model) https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker

[T2] Android Health Connect: steps and permissions https://developer.android.com/health-and-fitness/health-connect/features/steps

[T3] Apple HealthKit documentation https://developer.apple.com/documentation/healthkit

[T9] Corbett & Anderson, Knowledge Tracing https://doi.org/10.1007/BF01099821

[T10] ICO, data protection by design https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/guide-to-accountability-and-governance/data-protection-by-design-and-by-default
