# Architecture: Player System MVP

**Current physical deployment:** [infrastructure map](operations/INFRASTRUCTURE.md) and [public /play release](operations/PUBLIC_SIDE_BY_SIDE.md),2026-11-16. New `/play/` uses Alpha→mTLS→OLE backend/data/speech→desktop Strata; original root site retains its Alpha stack/data. Existing Cloudflare tunnel/hostname unchanged. The one-laptop diagram and MVP assumptions below are the historical8Nov baseline; later topology/product/schema records supersede changed behavior.

Historical status: **Confirmed for MVP** (8 Nov 2026). Website-only client; backend designed for the future wall dashboard and iPhone app.

## 1. Shape

```
             Cloudflare (your domain, TLS)
                        │  Cloudflare Tunnel (no open ports on the server)
                        ▼
┌───────────────────────── server laptop · Docker Compose ─────────────────────────┐
│  cloudflared ──► nginx ──┬── /            static React build (website)            │
│                          └── /api/v1/*    FastAPI (uvicorn) ──► PostgreSQL 16      │
│                                               │                     ▲              │
│                                               └── optional AI gateway (off)        │
│  backup (nightly pg_dump → ./backups, 14-day retention)  ─────────────┘           │
└────────────────────────────────────────────────────────────────────────────────────┘
```

**Why:** one authoritative backend and database (three-screen requirement), no extra infrastructure (no queue, no cache, no WebSocket server) until a real need appears, and nothing exposed except through the tunnel.

## 2. Repository layout

```
progress-tracker/
├─ backend/                FastAPI modular monolith (Python 3.12)
│  ├─ app/
│  │  ├─ domain/           pure, dependency-free engines
│  │  │   enums · catalogue · config · lifecycle · progression · planning · feedback · insights · reflection
│  │  ├─ core/             settings, logging, security, time, errors → HTTP
│  │  ├─ db/               SQLAlchemy models, session, Alembic migrations
│  │  ├─ services/         application services (one per area): auth · players · skills · goals · quests ·
│  │  │                    planning · progression · views (read models: status, insights, history, log)
│  │  ├─ ai/               optional AI gateway with deterministic fallback
│  │  └─ api/v1/           FastAPI routers + Pydantic request schemas
│  └─ tests/  unit/ (domain) · integration/ (API + real Postgres)
├─ frontend/               React 18 + TypeScript + Vite website
│  └─ src/  api/ (client, types, query hooks) · components/ · flows/QuestFlow (brief → focus → debrief → reward)
│           pages/ (Auth, Onboarding, Status, Attributes, Quests, Chronicle, Player) · styles/app.css (design system)
├─ e2e/                    Playwright journeys against the real stack (restarts the server mid-test)
├─ deploy/                 docker-compose.yml, nginx.conf, backup script, .env.example
├─ docs/                   ARCHITECTURE · DATABASE_SCHEMA · API_DOCUMENTATION · TESTING · DEPLOYMENT
├─ design/                 approved prototype (reference only, not production code)
├─ architecture/           September design notes (superseded by docs/, kept for history)
└─ PROJECT_STATUS · IMPLEMENTATION_PLAN · DECISIONS · OPEN_QUESTIONS
```

## 3. Layers and the rules between them

| Layer | Knows about | Never does |
|---|---|---|
| `api/v1` routers | services, Pydantic schemas | business rules, SQL |
| `modules/*/service.py` | domain, repositories, the DB session (one transaction per use case) | HTTP details |
| `modules/*/repository.py` | SQLAlchemy models | business rules |
| `domain/*` | nothing outside itself (stdlib only) | I/O, clock, database, framework imports |
| `ai/` | its own Pydantic contracts | write authoritative state |

Each client (website now; phone and wall later) talks only to `/api/v1`. No business logic lives in the frontend: it renders server-computed XP, levels, development scores, plans and insights.

## 4. Progression (authoritative, backend only)

Three measures that are never mixed:

| Measure | Engine | Moves on |
|---|---|---|
| XP, Player level, attribute level | `progression.quest_xp`, `level_from_xp` | meaningful quest completion and bonuses |
| Skill state → attribute development (radar) | `progression.evaluate_skill_state`, `development_score` | evidence meeting written rules |
| Rank | `progression.compute_rank` | cleared trials across attributes plus real-stakes proofs |

**XP formula** (all numbers in `domain/config.py → ProgressionConfig`, overridable without code changes):

```
award = base[difficulty] × duration × outcome × help × kind × below_level × same_skill_decay   (then daily soft cap)
  base         = {1:20, 2:40, 3:70, 4:110, 5:160}
  duration     = clamp(0.75 + 0.25 × estimated_minutes/60, 0.75, 1.25)   ← estimate, never actual time
  outcome      = cleared 1.0 · partial 0.5 · not cleared → 10 XP flat if the quest was started, else 0
  help         = none 1.0 · hint 0.75 · solution 0.5     (only where help applies)
  kind         = main 1.2 · daily 1.0 · side 0.8 · challenge 1.3 · exploration 1.0
  below_level  = ×0.5 when difficulty < (verified skill state − 1)
  same skill   = nth completion of one skill in a local day × 1/(1 + 0.5·(n−1))
  daily cap    = XP above 1,500 in a local day × 0.25
  tiny quests  = estimates under 5 min earn a flat 5 XP
bonuses (once each, by idempotency key): daily clear 30 · milestone 100 · main quest 300 · skill advance 50
level band L→L+1 = round(100 × L^1.35) (Player)  ·  round(60 × L^1.35) (attribute)
```

**Duplicate protection** works at three layers:
1. The lifecycle state machine rejects a second `complete`.
2. `xp_ledger` has `UNIQUE(player_id, idempotency_key)`, with keys like `quest:{id}:completion` and `daily_clear:{date}`.
3. Write endpoints accept an `Idempotency-Key` header, so a retried request replays the stored response instead of acting twice.

**Single-credit evidence:** each evidence row has exactly one `skill_id`, and quest evidence is `UNIQUE(quest_id)`. Character's pattern evidence is computed at day rollover with keys `pattern:{skill}:{date}`, so the same behaviour can never be counted twice.

## 5. Planning

`domain/planning.plan_day` builds a real timeline for the Player's local day:
- **Free time:** waking hours minus every protected block, including sleep that crosses midnight.
- **Selection:** quests are scored by a weighted sum of attribute priority, goal priority, quest priority, deadline urgency, neglect and North Star value, minus a reschedule penalty. Selection is greedy with same-attribute decay, which redistributes attention across the six attributes.
- **Limits:** at most 3 core quests and 2 optional, at most 2 per skill.
- **Life quests:** they run only inside a block that can host their attribute (exercise → Health, relationship → Connection), clear of other blocks. Sleep, work and leisure never host.
- **Modes:**
  - **Low energy:** trims quests to their minimum versions, drops optional ones and holds difficulty.
  - **Minimum Clear:** under 30 focus minutes, offers up to 3 options of 20 minutes or less.
  - **Recovery:** triggered by a gap of 2+ days or 3 days under 50% completion. One core quest, a 45-minute cap and no bonus quests, for 3 days.
  - **Rest:** an empty plan by choice.
- **Capacity shrink:** the budget shrinks after a weak week (under 60% cleared).
- **No backlog:** unstarted quests from past days expire at rollover, and anything the planner doesn't pick is "deferred", never owed.
- **Explanations:** every item and deferral carries a reason, and every plan carries notes.

**Day rollover** runs lazily on a Player's first request of a new local day; no scheduler is needed. It does five things:
- Expires stale quests.
- Writes the `day_summaries` row.
- Writes Character pattern evidence.
- Snapshots progress history.
- Re-evaluates recovery.

The rollover is idempotent: one `rollover_date` per Player, under a row lock.

## 6. Concurrency, transactions and time

- **Quest completion is one transaction:**
  - lock the quest row (`SELECT … FOR UPDATE`)
  - check the version (`If-Match`)
  - lifecycle transition
  - feedback row
  - evidence row
  - skill re-evaluation and state history
  - ledger entries
  - recomputed attribute and Player progress
  - achievements
  - System Log entries
  - sync event

  Any failure rolls back everything.
- **Optimistic concurrency:** `version` columns on quests, goals and plans. A stale `If-Match` returns `409 Conflict`, so two devices can't overwrite each other silently.
- **Commit before reply:** the request's database session is a `scope="function"` dependency, so it commits before the response is sent. A client that gets `201` can immediately read its own write (found by e2e; regression test `test_commit_order.py`).
- **Time:** all timestamps are `timestamptz` in UTC. Each Player has an IANA timezone, and "local date" is always computed server-side from it. API timestamps are ISO-8601 with an offset.

## 7. Authentication, devices and privacy

- **Credentials:** email and password, hashed with Argon2id.
- **Tokens:** a 15-minute access JWT plus a rotating refresh token, stored hashed in `sessions` and linked to a `devices` row (web now; phone and wall later). The access token lives only in memory in the website. Replaying the previous refresh token within 30 s is treated as a lost response (page reloaded mid-refresh); after that it is treated as theft and the session is revoked. Changing the password signs out every other session.
- **Website:** the refresh token is in an `HttpOnly; Secure; SameSite=Lax` cookie, with a CSRF double-submit token on cookie-authenticated writes. Future native clients use bearer tokens through the same endpoints.
- **Single-owner MVP:** `POST /auth/setup` works only while no Player exists, and registration is otherwise closed (`ALLOW_REGISTRATION=false`). Every table still carries `player_id` and every query is scoped by it, so multi-user is a configuration change.
- **Login rate limits:** nginx `limit_req` plus an in-app per-IP limiter.
- **Privacy:**
  - Private skills (Intimacy) are excluded from the radar, reports, sync payloads for display devices, and AI.
  - Mental Well-being is self-reported only.
  - The future wall dashboard gets a `display` scope that returns no free text and no private skills.
- **Data ownership:** `GET /me/export` returns a full JSON export. `DELETE /me` (password confirmation) deletes everything in one transaction. Nightly encrypted-at-rest backups stay on the server disk.

## 8. Future three-screen readiness (built now, used later)

| Capability | MVP provision |
|---|---|
| Shared identity | one `players` table, sessions per device |
| Device management | `devices` table + list/revoke endpoints |
| Sync and offline | `events` outbox (monotonic `seq`) written in the same transaction as each change; `GET /sync/changes?since=` |
| Real-time | the outbox can feed Server-Sent Events later without touching write paths |
| Conflict resolution | `version` + `If-Match` → 409 with the current resource |
| Retry-safe writes | `Idempotency-Key` header |
| Wall display | `display` token scope + `GET /status?view=display` (privacy-filtered) |

## 9. AI: optional and isolated

- **Off by default** (`AI_ENABLED=false`). The app is complete without it.
- **`ai/gateway.py`** is one OpenAI-compatible HTTP client with configurable `AI_BASE_URL`, `AI_MODEL`, `AI_API_KEY`, timeout and output cap. It works with Strata, OmniRoute, Ollama, LM Studio and OpenAI-compatible endpoints. Failures fall back deterministically.
- **Features return proposals** (goal decomposition, quest suggestions, reflection wording). They are validated against Pydantic schemas and domain rules. Accepting a proposal goes through the normal endpoints, so AI never writes Player state.
- **Prompts treat Player text as data.** Requests are logged with latency, status and token counts, never content.
- **Milestone 5 decides whether to ship it:** only if it is clearly useful and doesn't threaten the core.

## 10. Observability

- **Logs:** structured JSON with request ID, route, status and latency. Personal content, tokens and passwords are never logged.
- **Health:** `/health` (process) and `/ready` (database).
- **Timing:** plan generation and AI latency are logged as fields. Prometheus is deferred until it's needed.
