# Project status

**Phase:** 2, Engineering (MVP authorised 8 Nov 2026)
**Current milestone:** 1, Engineering foundation (in progress)
**Updated:** 8 Nov 2026

## Summary
Phase 1 design (v2, six-attribute Complete Human model) was approved. In the first build session, package installs turned out to be blocked, so FastAPI, SQLAlchemy, Postgres drivers and Vite couldn't be installed. You chose to enable installs and keep the approved stack. Meanwhile, everything that doesn't need those packages is built and tested.

## Done this session
| Item | Evidence |
|---|---|
| Repository assessment | No application code existed; docs and the prototype are kept as reference |
| Architecture, database schema, API contract, testing and deployment plans | `docs/` |
| Deterministic domain core: catalogue (6 attributes, 35 skills, starter templates), configurable XP/level/rank formulas, anti-farming, duplicate-proof ledger semantics, evidence-based skill ladder, development score, achievements, Character pattern evidence, quest and goal lifecycles, timeline daily planner (protected time, capacity, priorities, life slots, low energy, Minimum Clear, recovery, rest), feedback adaptations, insights, daily reflection | `backend/app/domain/` |
| 85 unit tests passing (plus a 5,100-day randomised stress run of the protected-time guarantee) | `backend/tests/unit/`, `docs/TESTING.md` |
| Three engine bugs found by tests and fixed | `docs/TESTING.md` |

## Also done
- Local git repository created (`main`). Commits so far: design + domain core; this status update.
- Deployment target confirmed: Linux server laptop with host `cloudflared` (D53–D55).

## Next (needs package installs enabled, in a new chat)
1. Backend skeleton, SQLAlchemy models, Alembic migration, persistence tests on Postgres 16.
2. Authentication with devices and sessions.
3. Frontend skeleton with the prototype's design tokens.
4. Then Milestones 2–6 as in `IMPLEMENTATION_PLAN.md`.

## Risks
| Risk | Mitigation |
|---|---|
| Installs stay blocked | Fallback: the dependency-free domain core can sit behind Starlette + SQLite with no rework of the engines |
| Laptop server sleeps or reboots | Compose `restart: unless-stopped`, lid/sleep settings, nightly backups, uptime monitor (`docs/DEPLOYMENT.md`) |
| Self-reported evidence can be gamed | Rules count independence and distinct days; proofs and trials gate the top states and rank |
| Scope creep from the three-screen vision | Website only; backend provisions (devices, sync outbox, display scope) without building other clients |
