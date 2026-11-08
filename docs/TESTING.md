# Testing

Rule: nothing is reported as done until it's implemented and tested here.

## Run

```bash
# Backend: unit (no database) + integration (real Postgres 16)
cd backend
TEST_DATABASE_URL=postgresql+psycopg://postgres@localhost:5433/player_test python -m pytest
python -m pytest tests/unit -q                        # domain engines only, ~0.3 s

# Frontend: type check, unit tests, production build
cd frontend
npx tsc --noEmit && npm test && npm run build

# End-to-end: real browser → real backend → real Postgres (needs frontend/dist)
E2E_DATABASE_URL=postgresql+psycopg://postgres@localhost:5433/player_e2e python -m pytest e2e -q
```

The e2e suite migrates its database from scratch, starts uvicorn itself (serving `frontend/dist` through `STATIC_DIR`) and **restarts it mid-journey** to prove nothing is lost. Screenshots land in `e2e/screenshots/` (git-ignored).

## Current status (8 Nov 2026)

| Layer | Tests | Result |
|---|---|---|
| Backend unit (domain engines) | 96 | ✅ all pass |
| Backend integration (API + Postgres) | 49 | ✅ all pass |
| Backend line coverage | | 94% |
| Frontend unit (Vitest + Testing Library) | 6 | ✅ all pass |
| End-to-end (Playwright, Chromium) | 5 | ✅ all pass; 20+ repeated runs after the last fixes |
| Production deployment files | | `docker compose config` valid; backup → restore round trip verified on Postgres 16. Images weren't built here: this workspace can't reach Docker Hub (see DEPLOYMENT.md) |

### Backend suites

| Suite | Tests | What it proves |
|---|---|---|
| `unit/test_catalogue_config.py` | 5 | 6 attributes in order, 35 skills as specified, privacy and pattern flags, templates valid, config overrides |
| `unit/test_lifecycle.py` | 14 | Every quest transition; duplicate completion rejected; skip needs a reason; reschedule limit; expiry; goal states |
| `unit/test_progression.py` | 25 | Level curve; XP from the estimate, not time; anti-farming; duplicate-proof ledger; skill ladder; development never drops when skills are added; rank needs trials and proofs; achievements; Character patterns |
| `unit/test_planning.py` | 23 | Budget, priorities, protected time (randomised 300 days; one-off 5,100-day stress run); life quests in host blocks; low energy, minimum, rest, recovery; DST; **quests the Player schedules for today outrank System suggestions** |
| `unit/test_feedback_insights.py` | 20 | Feedback validation; estimate learning; adaptations; insights; **a brand-new Player isn't told every attribute "has gone quiet"** |
| `unit/test_timeutil.py` | 8 | Canonical and legacy IANA zones (`Asia/Calcutta`, which Chrome reports) accepted; junk rejected |
| `integration/test_auth.py` | 10 | One-time setup; login; refresh rotation; CSRF; theft detection after the grace window; **a lost refresh response is forgiven within 30 s**; logout; rate limit; display scope; **password change signs out other sessions** |
| `integration/test_persistence.py` | 5 | Migrations up/down; database constraints; cascade delete; restart with a fresh engine keeps everything |
| `integration/test_player_api.py` | 7 | Onboarding is atomic; Focus limit; North Star, capacity, blocks; export; delete |
| `integration/test_quests_api.py` | 8 | Lifecycle endpoints; 409s; `If-Match`; idempotent replay; **4 threads completing one quest award XP once**; injected failure rolls everything back |
| `integration/test_planning_progression.py` | 10 | Check-in → plan; rollover; recovery; progression, history, insights, reflection, sync |
| `integration/test_ai_gateway.py` | 8 | AI off → rules; bad JSON, invalid values, pattern-only skills, timeouts, connection errors and 503s → rules; nothing written |
| `integration/test_commit_order.py` | 1 | **The transaction commits before the response starts** (fails without the fix) |

### End-to-end journeys (`e2e/test_journeys.py`)

| Test | Covers (MVP definition of done) |
|---|---|
| `test_full_journey` | First-run setup → onboarding (North Star, Focus limit enforced, development areas, two goals with milestones and specialisations, time and protected blocks) → today's plan → add a quest for today → start, pause, resume, "I'm stuck", finish → debrief → reward with evidence → quest shows Done and XP → skip with a reason → low-energy check-in replans → radar → Wealth → skill ladder and evidence ledger → history and log → complete a milestone → new main quest → reflection → capacity → **server restart, data and session intact** → sign out and back in. No console errors |
| `test_responsive` ×3 | Every screen at 390, 768 and 1440 px: no horizontal overflow, the right navigation (tab bar or rail), no console errors |
| `test_works_without_llm_and_rejects_wrong_password` | Wrong password is refused; with AI off, "Suggest structure" still fills in a goal from rules |

### Frontend unit tests

`src/__tests__/logic.test.ts` (focus timer comes from server time and never runs negative; error messages) and `ui.test.tsx` (radar axes are six keyboard-operable buttons; segmented controls expose `aria-pressed`).

## Bugs found by tests and fixed

Domain (Milestone 1):
1. Minimum Clear offered a quest on a day with zero focus time. It's now a rest day.
2. Minimum Clear could pick a window shorter than the quest.
3. With overlapping protected blocks, a life quest could land in shared time.

Found by the e2e suite this session:

4. **Browsers report legacy time zones** (`Asia/Calcutta`), and slim Python images ship no zone data, so first-run setup failed. Added the `tzdata` package.
5. **Every attribute "had gone quiet" on day one.** Neglect is now counted from the Player's start date.
6. **A quest added "for today" didn't appear until tomorrow.** Today is replanned on creation, and the Player's own quests outrank System suggestions.
7. **Reloading the page during a token refresh signed the Player out** (theft detection fired on a lost response). Added a 30 s grace window.
8. **Read-your-own-write race:** FastAPI ran the commit *after* sending the response, so onboarding could say "done" while the next request still saw "not onboarded" (about one run in five). The session now commits before the response.
9. Layout overflowed sideways on phones (attribute page) and tablets (Player page). Fixed the grid sizing; the skill constellation becomes a list on phones.

Found while documenting:

10. Changing the password didn't sign out other devices. It does now.

Found on the first real deploy:

11. A database password containing `@` broke the connection URL (the backend tried to reach host `0245@db`). The password is now passed separately and never parsed as part of a URL; covered by a unit test and a migration run with `x@y:z/0245`.
12. The Docker image was missing `email-validator` (my test environment had it by accident). Added it, and the full suite now also runs in a clean environment with only the declared packages.

## Not covered yet
- Visual regression (screenshots are captured but not diffed).
- Firefox and Safari (Chromium only in this workspace). Test once on your iPhone's Safari after deploying.
- Full screen-reader walkthrough. The test suite checks labels, roles and keyboard use of the radar; a manual VoiceOver pass is recommended.
