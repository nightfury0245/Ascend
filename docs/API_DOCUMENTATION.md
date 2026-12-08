# API (v1)

Status: **Implemented and tested (8 Nov 2026).** This page matches the running code; integration tests in `backend/tests/integration/` exercise every route. FastAPI also serves the live OpenAPI schema at `/api/v1/openapi.json` and interactive docs at `/api/docs`. That is disabled in production unless `EXPOSE_DOCS=true`.

Base path `/api/v1`. JSON only. Timestamps are ISO-8601 with an offset (UTC). Local dates are `YYYY-MM-DD` in the Player's timezone.

## Conventions

| Topic | Rule |
|---|---|
| Auth | `Authorization: Bearer <access>` (native clients) or the session cookie plus `X-CSRF-Token` (website) |
| Concurrency | Resources return `version`; updates send `If-Match: <version>` → `409 conflict` if stale, with the current resource |
| Retries | `Idempotency-Key: <uuid>` on POST actions replays the first response for 48 h |
| Errors | `{"error": {"code": "invalid_transition", "message": "Can't pause a quest that is done.", "details": {}}}` |
| Status codes | 400 domain validation · 401 · 403 · 404 · 409 conflict / invalid transition / duplicate · 422 schema · 429 rate limit · 503 dependency down |
| Pagination | `?limit=&cursor=` → `{"items": [...], "next_cursor": "…"}` |
| Privacy | Private skills appear only to `full`-scope tokens; `display` scope never receives free text |

## Auth and account

| Method | Path | Notes |
|---|---|---|
| GET | `/auth/status` | `{setup_required, registration_open}` so the website knows whether to show first-run setup |
| POST | `/auth/setup` | First-run only: creates the owner Player. 403 once a Player exists |
| POST | `/auth/login` | `{email, password, device: {kind, name}}` → access token + refresh cookie. Rate-limited |
| POST | `/auth/refresh` | Rotates the refresh token (cookie + `X-CSRF-Token` for the website; `{refresh_token}` in the body for native clients). Replaying the previous token within 30 s is treated as a lost response and rotates again; later replay is treated as theft and revokes the session |
| POST | `/auth/logout` | Revokes the current session |
| GET / DELETE | `/devices`, `/devices/{id}` | List and revoke devices and their sessions |
| GET / PATCH | `/me` | Name, title, timezone (any IANA name, including legacy aliases such as `Asia/Calcutta`); `planner_uses_profile` (Settings: the AI Director may use approved profile answers, default on); `planning_notice_seen: true` dismisses the one-time planning-data notice (`planning_notice_pending` in the response) |
| POST | `/me/password` | `{current_password, new_password}`; signs out the Player's other sessions |
| GET | `/me/export` | Full JSON export of everything the Player owns |
| DELETE | `/me` | `{password}`, deletes the account and all data |

## Onboarding and purpose

| Method | Path | Notes |
|---|---|---|
| GET | `/onboarding/catalogue` | Six attributes, 35 skills, starter templates (for the UI) |
| POST | `/onboarding/complete` | One atomic call (see below) |
| GET / PUT | `/north-star` | `{statement, values[1..3], aspiration}` |

`POST /onboarding/complete` body:

```json
{ "display_name": "Dheeraj", "timezone": "Asia/Kolkata",
  "north_star": {"statement": "...", "values": ["Craft","Freedom","Family"], "aspiration": "..."},
  "priorities": {"money":"grow","career":"focus","relationships":"maintain","workout":"grow","health":"dormant"},
  "capacity": {"weekday_minutes": 110, "weekend_minutes": 180, "wake_time": "07:00", "sleep_time": "23:30", "preferred_window": "evening"},
  "protected_blocks": [{"label":"Work","category":"work","start_time":"10:00","end_time":"19:00","days_of_week":[0,1,2,3,4]}],
  "development_areas": [{"attribute":"career","skill_key":"earning_power","claimed_state":2}],
  "goals": [{"title":"…","attribute":"career","skill_key":"earning_power","priority":"critical","target_date":"2027-03-31",
             "serves_value":"Craft","milestones":["Foundations","Pattern mastery"],"specialisations":["Graphs"]}] }   // 0–6 goals
```

## Player Status (the main screen)

`GET /status` returns one aggregate, so every client renders the same thing. `GET /status?view=display` (and any `display`-scope token, such as the future wall screen) gets a reduced version with no free text, North Star, notes or private skills.

```json
{ "player": {"name":"Dheeraj","level":21,"xp":{"total":9480,"into_level":280,"for_next":600},"rank":"D","title":"…"},
  "north_star": {...},
  "radar": [{"attribute":"health","development":31,"level":9,"priority":"grow"}, "... five core lanes, clockwise ..."],
  "today": {"plan_id":"…","mode":"normal","items":[...]},
  "active_quests": [...], "recent_achievements": [...], "system_messages": [{"tone":"warning","text":"…"}],
  "next_unlock": {"skill":"Graphs","rule":"5 of your last 7…","have":4,"need":5},
  "activation": {"stage":"initialized","mission":{"lane":"money","title":"Write one money number","why":"…","minutes":5,
                 "minimum_minutes":2,"criteria":["…"],"fallback":"…"},"alternatives":[...],"quest":null,
                 "next_mission":{...},"next_note":"…","focus_lanes":["money"],"lane_note":"…"} }
```

`activation` is the Act I first-session rail (`VISION-FIRST-SESSION`). It is `null` once the stage is `activated` or `exited`; players who had already cleared a quest before migration `0003` start at `activated`.

### Act I and the interaction ledger

| Method | Path | Notes |
|---|---|---|
| POST | `/activation/mission` | `{lane, event}`. Career has no Act I mission (its first real action comes from the Career Scan route) → 400. Before an outcome: creates (or switches to) the Act I quest for that lane, scheduled today (an unfinished previous mission is cancelled). After the outcome: adds that lane's mission as the next quest and finishes Act I. A retried `event.event_id` returns the same quest. Dormant lane → 400; after Act I → 409. |
| POST | `/activation/finish` | No body. Ends the tutorial from the result receipt after the owned first mission is done; no additional target form. Idempotent when already finished/exited. No result → 409. Awards nothing. |
| POST | `/interactions` | One named interaction (`DATA-UX-001`). Strict allow-lists for `event_name`, `screen_id`, `cta_id`, `result`, `reason_code`; `context` keys `lane, quest_kind, effort_band, entry_point, outcome, ui_version, route_source, has_cv, has_note` (short strings). Each event is stored with an `event_class` (`journey`, `setup`, `attempt`, `reward`, `ui`). Clients may send only `setup.scan_opened` of the setup events; the others are recorded by the server → 400. Unknown names/fields → 422; bad context → 400; reused `(session_id, sequence)` → 409; repeated `event_id` → `{duplicate:true}`. Returns `{event_id, stage, duplicate}`. |
| GET | `/interactions/summary?days=7` | Owner-scoped observed event/screen/CTA counts, support actions, completion outcomes, self-reported minutes and explicitly selected engagement ratings. Window 1–90 days. Does not infer gaze, emotion, total app time or abandonment. |
| POST | `/quests/{id}/support` | `{trigger: entry\|stuck\|smaller, available_minutes: 0..240, budget_source: user_input\|quest_estimate}`. Fixed policy uses the owned quest and recent explicit feedback. Returns occurrence ID/time, policy/hash, action/reason, steps, minutes, full completion check and `awards_xp:false`. Idempotency-Key supports concurrent retries. Closed/no-fitting-time states withhold work. No new quests or reward changes. |
| GET | `/quests/{id}/support` | Last 50 support occurrences for this owned quest, including replay context and decisions. No cross-account access. |

### Career and Workout scans

| Method | Path | Notes |
|---|---|---|
| GET | `/scans/catalogue` | Versioned tap catalogue (`scan-v2`). Career: four outcomes (`interview`, `learn_skill`, `portfolio`, `job_search`) for the entry screen; the 3 clusters × 5 paths with skill chips are for the advanced "Explore paths" follow-up only. Workout: sports (max 3), goals, starting points, environments, equipment, windows, Health-planning scopes. |
| GET | `/scans/{career\|workout}` | `{status: new\|draft\|completed\|skipped, revision, data, missing, capacity, proposal, accepted, cv, ai_enabled}`. `cv` (Career only) is `{filename, skills, added_at}` or null. Any other lane → 404 (there is no relationship scan). |
| PUT | `/scans/{lane}` | `{revision, data}`: replaces the draft when `revision` is the last one the client saw; otherwise 409 `draft_conflict` with the server's `revision` and `data`. Fields and values outside the catalogue → 400 (the workout draft has no injury, body or medical field). |
| POST | `/scans/{lane}/route` | No body. A candidate route from the saved draft. Career is drafted by the AI Director by default from the structured snapshot (`outcome`, `note`, explored `path`/`skills`, the CV's derived skill list; never CV text); an unreachable, invalid or setup-first answer falls back to the rules route automatically with `fallback_reason: "ai_unavailable"`, and `planner_uses_profile: false` gives `fallback_reason: "ai_off"` with nothing sent. The first quest is always a real action. Workout never goes to the model. Nothing is created; a `setup.route_drafted` event records the source and safe input flags. |
| POST | `/scans/{lane}/route/stream` | Same proposal rules over SSE: `data: {type:status,message}`, then `data: {type:route,route}` after validation and commit, or `{type:error,code,message}`. Error events follow an HTTP 200 stream start. An interrupted stream is not a route. Status streaming is distinct from rendering unvalidated model tokens. |
| POST | `/scans/career/cv` | `{filename, content_base64}` (PDF, DOCX, TXT/MD; ≤ 2 MB). Read once in memory; only the catalogue skills it mentions, its SHA-256 and provenance are stored (`career_sources`); the file and text are discarded. Replaces an earlier CV. Unsupported/unreadable → 400. |
| DELETE | `/scans/career/cv` | Removes the CV's derived list; it is no longer used for routes. |
| POST | `/scans/{lane}/accept` | `{proposal_id, goal_title?, edits[], drop[], money, health}`: creates the lane goal (+ milestones, specialisations) and quests (first one today). A Money/Health **draft** goal is created only when that box is ticked. Stale proposal → 409; a retried tap returns the same result. |
| POST | `/scans/{lane}/skip` | Not now; no penalty. |

`GET /status` adds `scans: [{lane, status, focus, title, promise}]` for non-Dormant Career/Workout (Focus lanes first; titles "Scan your Career" / "Scan your Body"), `planning_notice` (bool), and in `activation`: `scan` (the lead Focus lane's scan card while it is unscanned and no Act I quest is live) and a nullable `mission`. A done quest includes `xp_correction: {amount, reason}` when its award was reversed.

Completion now also accepts `feel_explicit` and `engagement_explicit` (default false for legacy clients). Default values are not inferred ratings. Its response includes `activation_mission` and a nullable `next_quest` from the same active goal. The first-clear top-up has no minimum-time gate. AI goal proposals accept optional `attribute_hint`, preserved in a deterministic fallback. See [current integration](implementation/ADAPTIVE_SUPPORT_2026-11-14.md).

Activation reward amendment (2026-11-14): quest completion may return a `first_clear` entry in `bonuses`. This is the once-per-player bridge to Level 2 described in [the first-clear policy](data/FIRST_CLEAR_REWARD_POLICY.md); it is separate from ordinary `xp.amount`, does not award attribute XP, and does not set `daily_clear`. Starting or completing retired setup templates returns `409 retired_quest`.

Rewards: a quest recorded `not_cleared` earns **0 XP** and creates no evidence, even if it was started. Scans, uploads, routes, notices and settings never earn XP.

Stages move forward only and only on facts: `quest.started`/`quest.outcome_recorded` need the Act I quest to really be started/done (the server also moves these itself on `/quests/{id}/start` and `/complete`), the receipt needs a recorded outcome, and `target_saved`/`target_skipped` need the receipt. The client sends quest events only for the Act I quest.

## Attributes, skills, evidence

| Method | Path | Notes |
|---|---|---|
| GET | `/attributes` | Six attributes with priority, development, level, XP, last evidence, neglect flag |
| GET | `/attributes/{key}` | Skill tree (skills + specialisations), quests, goals, 12-week history, System Log entries |
| PATCH | `/attributes/{key}` | `{priority}`. A third Focus → `409 priority_limit`. Logged |
| GET | `/skills/{id}` | Ladder, verified and claimed state, next-rule progress, evidence ledger, state history |
| POST | `/skills` | Custom skill or specialisation (`parent_id`) |
| PATCH | `/skills/{id}` | Rename, awaken, archive, privacy, claimed state, rule overrides |
| POST | `/skills/{id}/evidence` | Manual evidence: `measurement`, `reflection`, `proof` (proofs start unverified until confirmed) |

## Goals (main quests in the UI)

| Method | Path | Notes |
|---|---|---|
| GET / POST | `/goals` | Filter by `attribute`, `status` |
| GET / PATCH | `/goals/{id}` | `If-Match` required on PATCH |
| POST | `/goals/{id}/status` | `{status}`. Lifecycle-checked. Completion awards the goal bonus once |
| POST | `/goals/{id}/milestones` | `{title}` |
| PATCH / DELETE | `/milestones/{id}` | `{title?, done?}`. Completing awards the milestone bonus once per milestone, even if reopened and completed again |
| PUT | `/goals/order` | Prioritise goals (ordered ids) |

## Quests

| Method | Path | Notes |
|---|---|---|
| GET | `/quests` | `?status=&date=&attribute=&kind=&goal_id=` |
| POST | `/quests` | All quest fields (title, description, attribute, skill, goal, milestone, difficulty, estimate, minimum, priority, expected outcome, criteria, deadline, host category, trial flag). With `scheduled_date` = today, today's plan is regenerated at once and the response adds `in_plan` and `deferred_reason`. Without a date the quest goes to the pool and the planner schedules it |
| GET / PATCH | `/quests/{id}` | `If-Match` on PATCH |
| POST | `/quests/{id}/start` · `/pause` · `/skip {reason}` · `/reschedule {date, confirm}` · `/cancel {reason}` | 409 on invalid transitions |
| POST | `/quests/{id}/complete` | Body: `outcome` + feedback. Returns a **ProgressResult** |

`POST /quests/{id}/complete` request and response:

```json
{ "outcome": "cleared", "actual_minutes": 52, "feel": "right", "engagement": 4, "help": "none",
  "blockers": [], "learning": "Union-find spots cycles", "reflection": null }
→ { "quest": {...}, "xp": {"amount":140,"lines":[["Base · difficulty 3, 60 min estimate","70"],["Total","+140 XP"]]},
    "bonuses": [{"kind":"daily_clear","amount":30}], "evidence": {...},
    "skill_changes": [{"skill":"Graphs","from":"practicing","to":"capable","proof":"5 of your last 7…"}],
    "levels": {"player": {"before":21,"after":22}, "attribute": {"career": {"before":14,"after":14}}},
    "development": {"career": {"before":44,"after":47}}, "achievements": [...],
    "adaptations": [{"code":"raise_difficulty","message":"The next Graphs quest gets harder, not longer."}],
    "daily_clear": true }
```

## Planning, check-in, capacity

| Method | Path | Notes |
|---|---|---|
| POST | `/checkin` | `{energy, focus_minutes?, mode?: "minimum" \| "rest"}` → regenerates today's plan |
| GET | `/plan/today` · `/plan/{date}` | Plan with items, roles, times, reasons, notes, deferrals |
| GET / PUT | `/plan/tomorrow` | Up to three options for tomorrow's first step (saves nothing) / keep one by `ref`; 409 if the options changed |
| PUT / DELETE | `/break` | Take a break (`days`: 3, 7, 14, 28 or null) / come back |
| GET | `/reviews/week/{date}` · `/goals/{id}/recap` | Weekly review / goal recap, from records only |
| POST | `/plan/today/generate` | Re-plan now. Started and finished items stay where they are |
| GET / PUT | `/capacity` | Weekday and weekend minutes, wake and sleep, preferred window |
| GET / POST / PATCH / DELETE | `/protected-blocks` | Sleep, work, exercise, relationships, leisure… |

## Feedback, reflection, history, insights

| Method | Path | Notes |
|---|---|---|
| GET / PUT | `/reflections/{date}` | Deterministic summary + your wins, challenges, insight |
| GET | `/progress/history?from=&to=` | Daily development, XP and level per attribute |
| GET | `/xp-ledger` | Paginated awards with breakdowns |
| GET | `/achievements` | Unlocked and locked |
| GET | `/insights` · POST `/insights/{key}/dismiss` | Computed on read from current data; dismissal hides an insight until its pattern changes |
| GET | `/system-log` | Every adaptation, with reasons |

## Sync, system, AI

| Method | Path | Notes |
|---|---|---|
| GET | `/sync/changes?since=<seq>` | Ordered change events for offline-capable clients |
| GET | `/health` · `/ready` | Liveness and database readiness |
| POST | `/ai/goal-proposal` | `{text}` → `{source, proposal: {attribute, skill_key, milestones[]}}`. Available during onboarding. With AI off, failing, slow or returning anything invalid, a deterministic rule-based proposal is returned instead. Nothing is saved |

## Calling pilot (schema 0007, OLE only)

For schema 0008 Career start-plan endpoints and schema 0009 phone linkage, see the sections below. Schema 0009 requires an explicit account-side phone link before calls can be requested.

Schema 0009 adds authenticated, onboarded `PUT /voice/phone` (`{number:string}`, up to 32 characters, E.164 after normalization) and `DELETE /voice/phone`. Only an account-owned keyed hash/last4 is saved; responses are masked. Changing/removing the phone revokes consent/cancels prepared calls. Settings add `phone_linked`, `phone_matches_pilot`, `phone_verified`. Saving does not verify ownership or authorize calls; linked hash must match the server's allow-listed pilot target. [Release and reset contract](implementation/SIGNUP_PHONE_RETEST_2026-11-14.md).

Paths below are relative to `/api/v1`. All require an authenticated, onboarded account; call history/cancellation are owner-scoped. No public voice callback endpoint exists.

| Method | Path | Contract |
| --- | --- | --- |
| GET | `/voice/settings` | Consent, configured-for-player flag, masked destination, live readiness/reason, provider-connected flag and exact fixed script. No secrets or raw number. |
| PATCH | `/voice/settings` | `{enabled: boolean}`; changes only calling consent. Turning off cancels prepared requests. Does not request a call. |
| GET | `/voice/calls` | Latest 30 owned call/preview records, masked destination and bounded transition events. |
| POST | `/voice/calls` | `{mode: "preview" \| "live"}`; defaults to preview. Requires `Idempotency-Key`. Preview persists an audit occurrence with no external call. Live requires the configured operator and every deterministic gate. Extra fields such as `to` are rejected. |
| POST | `/voice/calls/{id}/cancel` | Cancels an owned prepared request. Returns conflict once dispatch has begun; cannot promise to recall a provider request. |

No voice operation awards XP or clears quests. Live readiness requires server enablement, matching operator, valid/verified destination, provider credentials/caller ID, explicit consent, no active/uncertain call, fewer than one dispatch attempt that local day, and 09:00–21:00 local time. Worker rechecks before dispatch. Ambiguous dispatch is not automatically retried. The current OLE deployment has no provider and live calling is disabled. See [pilot details](implementation/CALLING_PILOT_2026-11-14.md).

## Optional Career start plans (schema 0008)

Later release adds the owned `/practice` overview, `/practice/sessions` creation/resume, owned session retrieval and answer submission under schema 0010. [Exact requests, redaction, grade/reward/retry rules](implementation/DAILY_FIVE_2026-11-15.md#api-and-persistence-schema-0010). Existing quests are never auto-cleared by these endpoints.

All routes require onboarded authentication and ownership of the quest. GET does not create a plan and reports eligibility. Save and the optional UI are restricted to active Career quests; removing an owned saved plan remains possible after closure.

| Method | Path (relative to `/api/v1`) | Contract |
| --- | --- | --- |
| GET | `/quests/{id}/action-plan` | `{plan,eligible,suggestion:{first_step,quest_hash,cues},awards_xp:false,reminders_enabled:false,opportunity_observed:"unknown"}` |
| PUT | `/quests/{id}/action-plan` | `{revision:UUID|null,quest_hash:64hex,cue_key:open_quest\|after_breakfast\|after_work\|custom,cue_text?:string<=120,rehearsed?:boolean}`. Existing Idempotency-Key replay supported. |
| DELETE | `/quests/{id}/action-plan?revision=<UUID>` | Removes the current owned plan; stale revision conflicts. |

Revisions are UUID tokens, not numeric counters. Quest content hash must match the preview before saving; instruction edits cause 409, ordinary timer changes do not. First step is derived by the server from the owned quest; clients cannot substitute one. Invalid/control-character custom cues and extra fields are rejected. Plan saves, optional self-reported mental rehearsal and removal never create evidence, XP, reminders or calls. Custom text is private, exported/deleted with the account and not sent to Strata. Separate descriptive `intervention` metadata is now included in foreground support responses and persisted under the support occurrence's context. [Canonical plan and tests](research/BEHAVIOR_DESIGN_UNIFIED.md).
# Foreground internet calling — schema0011

All routes below are relative to `/api/v1`, require an onboarded full-scope owner, and cannot grant rewards or complete quests. No phone number is accepted. [Contract/evidence](implementation/INTERNET_CALLING_2026-11-15.md).

| Method | Path | Meaning |
| --- | --- | --- |
| GET | `/internet-calls` | Five recent owned sessions; expire stale ringing/active sessions |
| GET | `/internet-calls/health` | Speech-service readiness only; no microphone access |
| POST | `/internet-calls` | `{speech_consent:true}`; manually ring this account for 30s; repeated taps resume the existing active/ringing session |
| POST | `/internet-calls/{id}/answer` | Claim for current authenticated sign-in/device; 10-minute cap |
| POST | `/internet-calls/{id}/greeting` | Transient greeting WAV; only the answering sign-in |
| POST | `/internet-calls/{id}/turn` | `{audio:base64 WAV,history?:[{role:user|assistant,content}]}`; mono16kHz PCM16,0.5–20s,≤900000 base64 chars; history≤6 messages/1200chars each; 12 attempted turns/call |
| POST | `/internet-calls/{id}/end` | Any owned full-scope sign-in may decline/hang up; idempotent for finished sessions |

Turn replies include transient transcript/reply/WAV, `source:strata|fallback|stop` and latency. Only lifecycle/attempt/status/source/latency/error-code metadata is persisted. A durable 70s busy claim prevents concurrent turn submissions; no ambiguous turn is automatically retried. Hangup discards a late model result. A call's completion has no game meaning. PSTN endpoints remain legacy/disabled, not prerequisites.

## Quest Builder (schema 0012, deployed to OLE main only)

See [implementation record](implementation/QUEST_BUILDER_2026-11-16.md). All routes need an onboarded player; builds are owner-scoped (404 otherwise).

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/quest-builder` | Lanes, styles, two fixed questions per lane, `ai_enabled`, `saved_answers` (only when the planner may use the profile), recent `building`/`ready` builds. |
| POST | `/quest-builder/next-question` | `{lane, style, answers[{q,a}] ≤5}` → `{done:false, question, options[3-4]}` or `{done:true}` (also when Strata is off/unusable). |
| POST | `/quest-builder/builds` | Same body, ≥2 answers → **202** build view with `status:"building"`, `eta_seconds`. 409 `ai_off`. A build already in flight is returned instead of a second. |
| GET | `/quest-builder/builds/{id}` | Build view: `status` building/ready/failed/accepted/dismissed, `elapsed_seconds`, `quest` (no battle keys), `plays` for answered battle questions. |
| POST | `/quest-builder/builds/{id}/answers` | Battle only, `{question_index, selected_index}`; same order/lock rules as Daily five; on the fifth answer pays `min(2×correct, 10 − practice XP already paid today)`. |
| POST | `/quest-builder/builds/{id}/accept` | Mission only → creates today's `source=ai` side quest; idempotent. |
| POST | `/quest-builder/builds/{id}/feedback` | `{value: spot_on|too_easy|too_hard|not_for_me}`. |
| POST | `/quest-builder/builds/{id}/dismiss` | Hides a building/ready/failed build. |

