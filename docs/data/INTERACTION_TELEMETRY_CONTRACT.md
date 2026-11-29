# Interaction telemetry contract

**Data ID:** `DATA-UX-001`
**Status:** contract remains a privacy/release draft; named event storage, state validation, owner-scoped observed rollups and adaptive-support audit are implemented locally as of 2026-11-14. See [current implementation](../implementation/ADAPTIVE_SUPPORT_2026-11-14.md). Gaze, emotional state and total attention are not inferred.
**Purpose:** create a privacy-bounded, deterministic record of what a player was shown, chose, started, completed or abandoned during the first-session activation journey.

## Why this is a separate contract

The existing `events` table is a server-side sync outbox, and `planning_decisions` explains system/planner decisions. Neither can answer: “Did the player see the primary mission?”, “Did they open it?”, “Did they start it?”, or “Did they leave before the receipt?”

Do not overload either record. A future implementation needs a dedicated interaction ledger and derived rollups.

## Data-minimization boundary

Record named product interactions, not indiscriminate surveillance.

- Do record a stable CTA identifier, screen, activation stage, result and safe contextual IDs.
- Do not record raw clicks everywhere, pointer coordinates, keystrokes, input values, goal text, notes, bank data, contact data, screenshots, DOM snapshots or session replay by default.
- Do not infer emotion, motivation, attention, financial status, health status or relationship quality from click behavior.
- Separate essential first-party functional diagnostics from optional product-analytics processing. Publish retention, export and deletion behavior before release.
- Event names/properties are a versioned contract. Unknown event names or properties are rejected, not silently stored.

## Append-only interaction event

Proposed future table/API shape:

| Field | Type | Rule |
|---|---|---|
| `event_id` | UUID | Client-generated; unique/idempotent. |
| `player_id` | UUID | Server-derived from the authenticated session; never supplied as arbitrary client input. |
| `session_id` | UUID | First-party session/journey identifier. |
| `sequence` | integer | Strictly increasing within `session_id`; detects missing/out-of-order events. |
| `occurred_at` | timestamp | Client timestamp plus server-received timestamp; server time is authoritative for ordering disputes. |
| `event_name` | enum | Must be in the versioned catalogue below. |
| `screen_id` | enum | Named screen/overlay, not a URL dump. |
| `journey_version` | string | Activation content/experiment version used for this player. |
| `activation_stage_before` / `after` | enum | The server validates allowed state transitions. |
| `subject_type` / `subject_id` | enum/UUID nullable | Safe references such as quest, lane or goal; never raw content. |
| `cta_id` | enum nullable | Stable identifier of the presented/activated CTA. |
| `result` | enum | `shown`, `accepted`, `declined`, `completed`, `deferred`, `error`, `dismissed`. |
| `reason_code` | enum nullable | Structured reason only; no free-text explanation. |
| `context` | validated JSON | Allow-listed fields such as lane key, quest kind, effort band and UI version. |
| `schema_version` | integer | Lets future readers interpret old events correctly. |

The server appends the event and records its resulting activation state in the same transaction. An event receipt returns the accepted ID and next state so the client can retry safely without double-counting.

## First-session event catalogue

| Event | Required fields | What it proves | What it does not prove |
|---|---|---|---|
| `activation.landing_viewed` | screen, stage, visible CTA IDs | The activation landing was delivered. | The player read or understood it. |
| `activation.primary_cta_impressed` | `cta_id`, stage, quest/lane ref | Primary action was visibly available. | The player noticed it. |
| `activation.primary_cta_activated` | `cta_id`, subject ref | Player activated the named primary CTA. | They completed the task. |
| `activation.lane_explained` | lane ref, result | Player opened/dismissed the lane explanation. | Comprehension. |
| `activation.alternative_selected` | selected lane/quest, reason code | Player chose a safe alternative. | Why beyond the selected structured reason. |
| `activation.target_saved` / `activation.target_skipped` | stage/result | Player saved or intentionally skipped the optional target step. | Goal quality or future commitment. |
| `quest.opened` | quest ref, entry point | The quest detail was opened. | The player started or performed it. |
| `quest.started` | quest ref | The player explicitly started a quest. | That real work occurred. |
| `quest.outcome_recorded` | quest ref, outcome/evidence mode | An outcome was submitted under a defined policy. | More than the policy supports. |
| `reward.receipt_viewed` | reward/quest ref | Reward receipt was presented. | The player understood it. |
| `activation.exited` | stage, structured exit reason | The tutorial was exited. | Dissatisfaction unless the player selected that reason. |
| `ui.error_presented` | error code, screen | A known product error was shown. | The root cause without system diagnostics. |

## Setup is not engagement (implemented 2026-11-11)

Per [ACTIVATION_CORRECTION_2026-11-10](../vision/ACTIVATION_CORRECTION_2026-11-10.md), every stored event carries an `event_class`:

| Class | Events | May count as engagement? |
|---|---|---|
| `journey` | `activation.*` | No. Delivery and choices only. |
| `setup` | `setup.scan_opened`, `setup.scan_skipped`, `setup.cv_added`, `setup.cv_removed`, `setup.route_drafted`, `setup.route_accepted`, `setup.notice_dismissed` | **Never.** Preparation, not a real-world action. |
| `attempt` | `quest.opened`, `quest.started`, `quest.outcome_recorded` | Only `quest.outcome_recorded` with an accepted outcome. A start is not evidence. |
| `reward` | `reward.receipt_viewed` | No. |
| `ui` | `ui.error_presented` | No. |

Setup events other than `setup.scan_opened` are recorded by the server (a per-player server session), so their inputs are facts, not client claims. `setup.route_drafted` stores only `lane`, `route_source` (`ai`/`rules`), `outcome`, `has_cv` and `has_note`, never the note, CV or route text. Setup events never move the activation stage.

## Deterministic activation state machine

```text
initialized
  → activation_landing_seen
  → mission_choice_opened
  → mission_selected
  → quest_opened
  → quest_started
  → outcome_recorded
  → receipt_seen
  → activated

At any pre-completion point: change_lane | defer | exit_tutorial
```

States are facts, not psychological labels. For example, call a cohort `mission_choice_opened_without_quest_started`; never label them “confused” merely because they stopped.

## Required rollups

The rollup worker receives append-only events and emits versioned daily/session facts:

| Rollup | Deterministic rule | Product question answered |
|---|---|---|
| `activation_funnel` | Count unique sessions reaching each state in sequence. | Where do players leave the journey? |
| `cta_conversion` | `primary_cta_activated / primary_cta_impressed`, by journey version. | Is the primary CTA understandable enough to act on? |
| `quest_start_rate` | `quest.started / quest.opened`. | Is quest detail helping or blocking action? |
| `honest_outcome_rate` | Outcomes by completed/partial/deferred/skipped/evidence mode. | Are alternatives being used rather than hidden? |
| `receipt_to_next_action` | Next named action within the same or a later session after receipt. | Does the receipt make the next step clear? |
| `first_session_error_rate` | Sessions with `ui.error_presented`, by error code. | Is a product fault blocking activation? |

Every rollup must store its input window, event-schema version, calculation version and count denominator. A dashboard must show “insufficient data” instead of manufacturing a conclusion from absent events.

## Interpretation rules

1. **Shown is not seen; seen is not understood.** An impression is delivery evidence only.
2. **Click is not consent or completion.** Treat `CTA activated`, `quest started` and `outcome recorded` as separate events.
3. **No event is ambiguous.** It can indicate network loss, blocking, privacy settings, a closed tab or no action. Report it as missing evidence.
4. **Player intent is self-reported or selected.** Never infer a personal reason from timing, repeated clicking or abandonment.
5. **System choices need their own provenance.** When the planner selects a starter quest, link its planning-decision ID and rule version; never attribute it to the player.

## Implementation gates

Before implementation, define consent posture, retention/deletion/export, role-based access, abuse/rate limits, idempotency, an event-schema validator, migration and test fixtures. The release must verify event ordering, double-submit resistance, cross-device behavior, privacy-property rejection and rollup reproducibility.
