# Implementation plan: Player System MVP (website)

Authorised 8 Nov 2026 ("Execution authorization: build Player System MVP"). Milestones run in order. Each one ends runnable, tested and recorded in `PROJECT_STATUS.md`.

**Environment note:** package installs were blocked in the first build session. Work that needs FastAPI, SQLAlchemy, Postgres drivers or Vite resumes in a new session once installs are enabled (your choice: approved stack, no substitutes).

## Milestone 1: Engineering foundation

| Step | Status |
|---|---|
| Repository assessment (docs + prototype only, no code to preserve) | ✅ Done |
| Architecture confirmation → `docs/ARCHITECTURE.md` | ✅ Done |
| Database schema → `docs/DATABASE_SCHEMA.md` | ✅ Designed |
| API contract → `docs/API_DOCUMENTATION.md` | ✅ Designed |
| Deterministic domain core (progression, planning, lifecycle, feedback, insights, reflection), 85 tests | ✅ Done, tested |
| Backend skeleton: settings, JSON logging, error mapping, health/ready | ⏳ Needs installs |
| SQLAlchemy models + first Alembic migration + persistence tests on Postgres 16 | ⏳ Needs installs |
| Auth: setup, login, refresh rotation, logout, devices, CSRF, rate limit + tests | ⏳ Needs installs |
| Frontend skeleton: Vite + React + TS, design tokens from the prototype, router, API client, login screen | ⏳ Needs installs |
| `git init` + `.gitignore` + first commit | ⏳ Needs file-deletion permission in your folder (git manages lock files) |

## Milestone 2: Player foundation
Onboarding (atomic) · Player profile · North Star · six attributes with priorities and the Focus limit · skill trees (awaken, add, specialisations, privacy) · goals and milestones · Player Status with radar from persisted data · attribute pages · integration tests.

## Milestone 3: Quest engine
Quest CRUD with all fields · lifecycle endpoints (start, pause, complete, skip, reschedule, cancel) with `If-Match` and `Idempotency-Key` · lazy day rollover (expiry, no backlog) · check-in · daily plan generation from persisted blocks, capacity and quests · template suggestions · Minimum Clear, low energy, recovery, rest · Today screen and focus run · tests including concurrent completion.

## Milestone 4: Progression
Completion transaction (feedback, evidence, skill re-evaluation, ledger, levels, development, achievements, System Log, sync event) · reward panel · skill-advance moment · history snapshots · XP ledger view · daily reflection · tests including injected-failure rollback.

## Milestone 5: Intelligence
Insights generation and display · deterministic adaptation applied to future plans (difficulty steps, learned estimates, lighter days) · Chronicle (weekly report, System Log, progression) · **optional** AI gateway (off by default), shipped only if it stays clearly isolated.

## Milestone 6: Product validation
Playwright end-to-end journeys (MVP definition of done, items 1–12) · responsive checks (390/768/1440) · accessibility pass · security checks · Docker Compose, nginx, backups · deployment on your server through the Cloudflare Tunnel · restart-survives-data test · final docs.

## Definition of done (from the authorisation)
Login · onboarding with North Star · goals across all six attributes · skills explored and managed · daily quests generated and managed · quests executed with feedback · XP and Player progression update correctly · attribute and skill development change meaningfully · history and insights · adaptive replanning after setbacks · remote browser access · restart without data loss · works with no LLM.
