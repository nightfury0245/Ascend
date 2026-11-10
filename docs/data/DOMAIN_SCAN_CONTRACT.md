# Domain scan data contract

**Data ID:** `DATA-DOMAIN-SCANS-001`
**Status:** draft; not implemented; 2026-11-10
**Scope:** Career Scan, Workout and Recovery Scan, scan drafts, user-provided sources, AI summaries and player-approved cross-lane candidates.

## Data categories

| Category | Examples | Handling boundary |
|---|---|---|
| Career profile | Player-confirmed skills, projects, desired route, capacity preferences. | Private account data; editable, exportable and deletable. |
| Career source | Resume/CV, portfolio URL, user-pasted content, Git/channel/personal-site link. | Explicit source-by-source consent; provenance and retention shown before processing. |
| Health constraint | Player-selected training limit, movement to avoid, clinician-guidance preference, private note. | Sensitive health data; isolated; no default AI access; no analytics/advertising use. |
| Workout profile | Goal, starting point, environment, equipment, sport/movement interests, activity preference, rhythm. | Private account data; player editable; share with AI only after scope confirmation. |
| Body-map constraint | Broad selected movement zone and non-diagnostic constraint choice. | Sensitive health-adjacent data; no organ/diagnosis/pathology field; excluded from AI by default. |
| Optional health habit | Player-selected Health candidate such as tobacco/alcohol/substance tracking/reduction, sleep or stress. | Sensitive; isolated from Workout and AI by default; no treatment/advice inference. |
| Derived summary | Structured facts, missing fields, confidence and extraction version. | Player-visible, correctable and linked to source; never treated as ground truth. |
| Cross-lane candidate | Suggested Money/Health draft with reason and source reference. | Requires explicit player approval before creation; no automatic state change. |

## Smart draft and cache contract

“Smart caching” means durable, transparent recovery—not hidden profile hoarding.

1. Create a local encrypted draft immediately when the player begins a scan. Key it by authenticated player, lane, scan version and draft ID.
2. Debounce save changes locally; sync an allow-listed draft patch to the server when online using an idempotency key and draft revision.
3. Show `Saved just now`, `Saving`, `Offline — saved on this device`, `Conflict — review changes`, or `Could not save` explicitly. Never fake a saved state.
4. On return, load server-confirmed draft plus unsynced local changes. Present a small conflict chooser if both changed; do not silently discard either.
5. Reuse confirmed facts only by reference: show “Using your capacity: 30 min/day — edit” rather than asking the same question again.
6. Cache derived summaries with source hash, parser/model version and consent scope. Re-parse only when the player changes a source, explicitly refreshes it, or authorizes a new purpose.
7. Expire raw source material according to a published retention setting; a retained summary must state that its source has expired or been deleted.

## Source ingest contract

| Field | Requirement |
|---|---|
| `source_id` | Server UUID, owned by one player. |
| `kind` | `resume_upload`, `pasted_text`, `portfolio_url`, `user_export`, `manual`. No undeclared source kind. |
| `purpose` | Specific requested use, such as `career_route_draft`; no broad “AI improvement” permission. |
| `consent_id` | Required before fetch/upload/parse; includes purpose, retention and revocation timestamp. |
| `source_hash` | Hash of bytes or normalized supplied text for provenance and duplicate detection. |
| `raw_retention_until` | Required for raw content; default must be documented and minimised. |
| `summary_version` | Parser/AI schema version, model identifier where applicable, and input source IDs. |
| `reviewed_at` | Set only when the player sees/edits/accepts the summary. |
| `deleted_at` | Revocation/deletion record; blocks further planner/model access. |

LinkedIn-specific policy: support a user-provided URL or user-export first. Do not scrape pages, automate login, request credentials or background-refresh a profile. Any future official API connection needs separate consent that names what will be collected, how it is used, how it can be revoked and how it can be deleted. LinkedIn’s API terms require valid consent before accessing member content and constrain profile-data storage/refresh. [LinkedIn API Terms](https://developer.linkedin.com/legal), [LinkedIn profile-data consent specifications](https://legal.linkedin.com/storing-member-data).

## AI Director input and output

### Allowed input

The Director receives only a player-approved, structured snapshot:

```text
lane, confirmed skills/goals, capacity reference, player-approved source summary,
unknowns, consent scope, route preference, and selected non-sensitive constraints.
```

### Prohibited input

```text
raw resume/CV by default; private health note; diagnosis; clinician records; bank details;
LinkedIn credentials/messages/connections; raw document URLs with access tokens; contacts.
```

### Required output

The Director returns a versioned candidate route, not direct state:

```text
route summary, one or two first quests, alternatives, explicit assumptions,
unknowns/questions, lane mapping, cross-lane candidates, and rationale.
```

The deterministic validator checks the schema, lane ownership, evidence policy, safety restrictions and cross-lane approval requirement. Only the player’s explicit acceptance creates a goal, quest or Money/Health candidate.

## Workout and health safety fields

Do not store free-text medical history as a convenience field. The initial structured set is:

| Field | Values | Default model access |
|---|---|---|
| `readiness_choice` | `no_constraint_shared`, `constraint_shared`, `prefer_not_to_say`, `pause_recommendations` | None until player approves scope. |
| `movement_limit` | Player-chosen controlled vocabulary plus optional private note. | No private note; selected limit only if player approves. |
| `intensity_preference` | `gentle`, `moderate`, `self_directed`, `follow_existing_plan`. | Player approved. |
| `clinician_guidance` | `none_shared`, `follow_existing_guidance`, `seek_guidance_first`. | Player approved categorical value only. |
| `health_planning_scope` | `workout_only`, `also_health`, `private`. | Enforced before cross-lane use. |

### Tap-first scan fields

| Field | Values | Rule |
|---|---|---|
| `career_path` | Versioned catalogue key; one primary plus one optional exploration key. | A choice is interest, not a proficiency assertion. |
| `career_outcome` | `interview`, `portfolio`, `career_switch`, `promotion`, `certification`, `job_search`, `custom`. | Interview remains selectable across every career path. |
| `skill_signal` | `{skill_key, state}` where state is `already_use`, `want_to_build`, `not_now`. | Catalogue is route-specific; free-text tags are private drafts until confirmed. |
| `movement_zone` | Broad-zone key only: neck/upper-back, shoulder, elbow/wrist/hand, lower-back, hip, knee, ankle/foot, other. | Do not encode organ, diagnosis, pathology, severity or treatment. |
| `movement_constraint` | `old_injury`, `current_discomfort`, `avoid_movement`, `follow_existing_guidance`, `not_an_issue`. | Player-controlled non-diagnostic constraint; optional. |
| `sport_interest` | Versioned catalogue key, up to three plus `other`. | Interest, not performance/evidence. |
| `health_habit_candidate` | `tobacco`, `alcohol`, `other_substance`, `sleep`, `stress`, `other`. | Creates Health candidate only after explicit confirmation; no default model access. |

If the player requests medical assessment, pain/injury treatment, diagnosis, or clearance, the product must say it cannot provide that. It may preserve the player’s choice to pause automated workout suggestions, but it must not generate rehabilitation or medical advice.

FTC guidance emphasizes clear notice and affirmative consent for sensitive/unexpected health data collection. The scan must disclose purpose, processing location, retention, AI access and deletion before collecting sensitive information. [FTC mobile-health best practices](https://www.ftc.gov/business-guidance/resources/mobile-health-app-developers-ftc-best-practices).

## Cross-lane candidate lifecycle

```text
source / player answer
  → structured candidate with reason and source reference
  → player reviews
  → accepts / edits / rejects
  → only accepted candidate creates a lane draft
  → approved draft may enter planning
```

Example: a Career route could propose “explore income-stability goal in Money.” It never creates a budget, income record or financial recommendation. A Workout schedule could propose “reserve recovery time in Health.” It never transfers a sensitive constraint without the chosen health-planning scope.

## Required tests before implementation

- Offline/reload/resume preserves a draft without duplicating or losing an answer.
- Cross-device draft conflict is visible and reversible.
- Source revocation removes raw material and blocks fresh model/planner use.
- A model request omits private health notes and all unapproved source content.
- Rejected cross-lane candidates do not create hidden lane state.
- LinkedIn URL input never triggers scraping/login/background refresh.
- The scan cannot emit a diagnosis, clearance claim, injury-treatment plan or financial advice.
- The scan cannot infer a health condition from a tapped body zone or interpret a selected substance-related health habit as addiction, withdrawal risk, or treatment need.
