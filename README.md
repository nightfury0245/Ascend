# Player System

A personal development System inspired by RPG progression. You are the Player. You grow across six attributes (Health, Wealth, Wisdom, Connection, Character and Contribution), guided by your North Star. Quests produce evidence; evidence develops skills; XP rewards effort; rank is earned through trials.

## Where things are

| Path | What |
|---|---|
| `backend/app/domain/` | The deterministic engines: progression, planning, lifecycle, feedback, insights. Pure Python, no dependencies |
| `backend/tests/` | Tests (`cd backend && python -m pytest`) |
| `frontend/` | Website (React + TypeScript + Vite), from Milestone 1 |
| `deploy/` | Docker Compose, nginx, backups, from Milestone 6 |
| `docs/` | Architecture, database schema, API, testing, deployment |
| `design/` | Approved interactive prototype and design brief (reference only) |
| `architecture/` | Early design notes from September 2026 (superseded by `docs/`) |
| `PROJECT_STATUS.md` · `IMPLEMENTATION_PLAN.md` · `DECISIONS.md` · `OPEN_QUESTIONS.md` | Project management |

## Run the tests

```bash
cd backend
python -m pytest
```

Requires Python 3.11+. The domain tests need only `pytest`.
