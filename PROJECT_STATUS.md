# Project status

**Phase:** 2, Engineering. **All six MVP milestones are built and tested.** Waiting on you: deploy on the server.
**Updated:** 8 Nov 2026

## Summary
The Player System website is complete for the MVP: backend (FastAPI + Postgres), website (React), end-to-end tests and the production Docker stack. Everything in the definition of done passes in tests except remote access, which needs the stack running on your server behind your tunnel (`docs/DEPLOYMENT.md`, about 15 minutes).

## Definition of done

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 1 | Log in | ✅ | e2e + `test_auth.py` |
| 2 | Onboarding with North Star | ✅ | e2e full journey |
| 3 | Goals across all six attributes | ✅ | Onboarding and Quests › Main quests, any attribute |
| 4 | Explore and manage skills | ✅ | Attribute pages: awaken, add, specialise, rename, privacy, log evidence |
| 5 | Daily quests generated and managed | ✅ | Planner + Today; add, edit, skip, move, cancel |
| 6 | Execute quests with feedback | ✅ | Focus run (server timer, pause, stuck) → debrief |
| 7 | XP and Player progression | ✅ | Reward panel; ledger; concurrent-completion test |
| 8 | Attribute and skill development change meaningfully | ✅ | Evidence-based ladder; development score |
| 9 | History and insights | ✅ | Chronicle: reflection, history, System log, insights, achievements |
| 10 | Adaptive replanning after setbacks | ✅ | Check-in, low energy, minimum and rest days, recovery |
| 11 | Remote browser access | ⏳ | First server build done 8 Nov; fixed a database-password bug it exposed; redeploy pending |
| 12 | Restart without data loss | ✅ | e2e restarts the server mid-journey; backup/restore verified |
| 13 | Works without an LLM | ✅ | AI off by default; rule-based fallback tested |

## Tests
145 backend (94% coverage), 6 frontend, 5 end-to-end, all passing. Details and the ten bugs the tests caught: `docs/TESTING.md`.

## Next
1. **You:** deploy on the server laptop (`docs/DEPLOYMENT.md`), then play for a week.
2. **Me, after you've used it:** tune difficulty and capacity defaults from your real feedback; Safari/iPhone check; decide whether to start the iPhone app or wall display next.

## Risks
| Risk | Mitigation |
|---|---|
| First image build happens on your server (Docker Hub is blocked here) | Images built on 8 Nov; one config bug found and fixed |
| Laptop sleeps or the disk fails | Lid/sleep settings, `restart: unless-stopped`, daily verified backups; copy `deploy/backups/` off the laptop |
| One password protects personal data | Add Cloudflare Access in front (Q11) |
| Self-reported evidence can be gamed | Rules count independence and distinct days; proofs and trials gate the top states and rank |
