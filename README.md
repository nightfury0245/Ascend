# Player System

A personal development system inspired by RPG progression. The current implementation uses six legacy attributes (Health, Wealth, Wisdom, Connection, Character and Contribution). The approved target product model is Couch Life's five core lanes; its versioned rationale and migration boundary live in the documentation bible. Quests produce evidence; evidence develops skills; XP rewards effort; rank is earned through trials.

## Where things are

| Path | What |
|---|---|
| `backend/app/domain/` | The deterministic engines: progression, planning, lifecycle, feedback, insights. Pure Python, no dependencies |
| `backend/tests/` | Tests (`cd backend && python -m pytest`) |
| `backend/app/` | FastAPI API: services, database models and migrations, auth, optional AI gateway |
| `frontend/` | Website (React + TypeScript + Vite) |
| `e2e/` | End-to-end browser journeys (Playwright) |
| `deploy/` | Docker Compose, nginx, backups: see `docs/DEPLOYMENT.md` |
| `docs/` | The durable project bible: [start here](docs/README.md). It contains vision, traceability, version records, implementation plans, data, operations, append-only logs, and the prioritized to-do list. |
| `design/` | Approved interactive prototype and design brief (reference only) |
| `architecture/` | Early design notes from September 2026 (superseded by `docs/`) |
| `PROJECT_STATUS.md` · `IMPLEMENTATION_PLAN.md` · `DECISIONS.md` · `OPEN_QUESTIONS.md` | Project management |

## Run it locally

```bash
# Postgres 16 on localhost:5433 with a database player_dev, then:
cd backend && pip install -e ".[dev]" && alembic upgrade head && uvicorn app.main:app --reload
cd frontend && npm ci && npm run dev          # http://localhost:5173 (proxies /api to :8000)
```

## Deploy

`docs/DEPLOYMENT.md`: Docker Compose on your Linux server, behind your existing Cloudflare Tunnel.

## Tests

See `docs/TESTING.md` for backend, frontend and end-to-end commands.
