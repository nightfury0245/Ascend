# API (v1)

Status: **Contract confirmed; implemented from Milestone 1.** FastAPI also serves the live OpenAPI schema at `/api/v1/openapi.json` and interactive docs at `/api/docs`. That is disabled in production unless `EXPOSE_DOCS=true`.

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
| POST | `/auth/setup` | First-run only: creates the owner Player. 403 once a Player exists |
| POST | `/auth/login` | `{email, password, device: {kind, name}}` → access token + refresh cookie. Rate-limited |
| POST | `/auth/refresh` | Rotates the refresh token. Reuse of an old token revokes the session |
| POST | `/auth/logout` | Revokes the current session |
| GET / DELETE | `/devices`, `/devices/{id}` | List and revoke devices and their sessions |
| GET / PATCH | `/me` | Name, timezone |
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
  "priorities": {"health":"grow","wealth":"focus","wisdom":"grow","connection":"maintain","character":"grow","contribution":"dormant"},
  "capacity": {"weekday_minutes": 110, "weekend_minutes": 180, "wake_time": "07:00", "sleep_time": "23:30", "preferred_window": "evening"},
  "protected_blocks": [{"label":"Work","category":"work","start_time":"10:00","end_time":"19:00","days_of_week":[0,1,2,3,4]}],
  "development_areas": [{"attribute":"wealth","skill_key":"earning_power","claimed_state":2}],
  "first_goal": {"title":"…","attribute":"wealth","skill_key":"earning_power","priority":"critical","target_date":"2027-03-31",
                 "milestones":["Foundations","Pattern mastery"]} }
```

## Player Status (the main screen)

`GET /status` returns one aggregate, so every client renders the same thing:

```json
{ "player": {"name":"Dheeraj","level":21,"xp":{"total":9480,"into_level":280,"for_next":600},"rank":"D","title":"…"},
  "north_star": {...},
  "radar": [{"attribute":"health","development":31,"level":9,"priority":"grow"}, "... six, clockwise ..."],
  "today": {"plan_id":"…","mode":"normal","items":[...]},
  "active_quests": [...], "recent_achievements": [...], "system_messages": [{"tone":"warning","text":"…"}],
  "next_unlock": {"skill":"Graphs","rule":"5 of your last 7…","have":4,"need":5} }
```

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
| POST | `/goals/{id}/milestones` · PATCH/DELETE `/milestones/{id}` | |
| POST | `/milestones/{id}/complete` · `/milestones/{id}/reopen` | Milestone bonus once per milestone |
| PUT | `/goals/order` | Prioritise goals (ordered ids) |

## Quests

| Method | Path | Notes |
|---|---|---|
| GET | `/quests` | `?status=&date=&attribute=&kind=&goal_id=` |
| POST | `/quests` | All quest fields (title, description, attribute, skill, goal, difficulty, estimate, minimum, priority, expected outcome, criteria, deadline, host category, recurrence) |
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
    "levels": {"player": {"before":21,"after":22}, "attribute": {"wealth": {"before":14,"after":14}}},
    "development": {"wealth": {"before":44,"after":47}}, "achievements": [...],
    "adaptations": [{"code":"raise_difficulty","message":"The next Graphs quest gets harder, not longer."}],
    "daily_clear": true }
```

## Planning, check-in, capacity

| Method | Path | Notes |
|---|---|---|
| POST | `/checkin` | `{energy, focus_minutes?, mode?: "minimum" \| "rest"}` → regenerates today's plan |
| GET | `/plan/today` · `/plan/{date}` | Plan with items, roles, times, reasons, notes, deferrals |
| POST | `/plan/today/generate` | Re-plan now (respects `not_before = now`) |
| POST | `/plan/today/accept-suggestion` | Turn a template suggestion into a real quest |
| GET / PUT | `/capacity` | Weekday and weekend minutes, wake and sleep, preferred window |
| GET / POST / PATCH / DELETE | `/protected-blocks` | Sleep, work, exercise, relationships, leisure… |

## Feedback, reflection, history, insights

| Method | Path | Notes |
|---|---|---|
| GET / PUT | `/reflections/{date}` | Deterministic summary + your wins, challenges, insight |
| GET | `/progress/history?from=&to=` | Daily development, XP and level per attribute |
| GET | `/xp-ledger` | Paginated awards with breakdowns |
| GET | `/achievements` | Unlocked and locked |
| GET | `/insights` · POST `/insights/{id}/dismiss` | |
| GET | `/system-log` | Every adaptation, with reasons |

## Sync, system, AI

| Method | Path | Notes |
|---|---|---|
| GET | `/sync/changes?since=<seq>` | Ordered change events for offline-capable clients |
| GET | `/health` · `/ready` | Liveness and database readiness |
| POST | `/ai/goal-decomposition` · `/ai/quest-suggestions` | Only when `AI_ENABLED`. Returns validated **proposals**; nothing is saved |
