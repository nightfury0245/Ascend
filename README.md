# Player System

A personal development System inspired by RPG progression. You are the Player. You grow across six attributes (Health, Wealth, Wisdom, Connection, Character and Contribution), guided by your North Star. Quests produce evidence; evidence develops skills; XP rewards effort; rank is earned through trials.

## Where things are

| Path | What |
|---|---|
| `backend/app/domain/` | The deterministic engines: progression, planning, lifecycle, feedback, insights. Pure Python, no dependencies |
| `backend/tests/` | Tests (`cd backend && python -m pytest`) |
| `backend/app/` | FastAPI API: services, database models and migrations, auth, optional AI gateway |
| `frontend/` | Website (React + TypeScript + Vite) |
| `e2e/` | End-to-end browser journeys (Playwright) |
| `deploy/` | Docker Compose, nginx, backups: see `docs/DEPLOYMENT.md` |
| `docs/` | Architecture, database schema, API, testing, deployment, [product vision](docs/PRODUCT_VISION.md), [OLE operations](docs/OLE_OPERATIONS.md), and [production operations](docs/PRODUCTION_OPERATIONS.md) |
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
