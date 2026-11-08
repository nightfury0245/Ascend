# Testing

Rule: nothing is reported as done until it's implemented and tested here.

## Run

```bash
cd backend
python -m pytest                    # all tests
python -m pytest tests/unit -q      # domain engines only (no database, no network)
```

## Current status (8 Nov 2026)

**85 unit tests, all passing.** They cover the dependency-free domain core. Run time is about 0.2 s.

| Suite | Tests | What it proves |
|---|---|---|
| `test_catalogue_config.py` | 5 | 6 attributes in clockwise order, 35 skills exactly as specified, privacy/sensitivity/pattern flags, templates reference real skills and valid host blocks, config overrides merge and reject unknown keys |
| `test_lifecycle.py` | 14 | Start/pause/resume/complete with active-time tracking; every terminal state rejects every action; **duplicate completion rejected**; skip needs a reason; reschedule keeps the original date, refuses past dates and enforces the limit unless confirmed; expiry only for unstarted quests; naive timestamps rejected; goal status machine |
| `test_progression.py` | 25 | Level curve boundaries, monotonicity and cap; XP formula uses the estimate, not actual time; help/partial/kind multipliers; honest-attempt XP only if started; **tiny-quest, below-level, same-skill-same-day and daily-cap anti-farming**; **ledger rejects duplicate awards**; stable bonus keys; skill ladder (Aware → Learning; Capable needs independence on distinct days; one-day farming doesn't advance; last-N window; Proven needs a real proof; no decay; unverified evidence ignored); development score never drops when skills are added; rank needs trials across attributes plus proofs; achievements unlock once; Character pattern evidence (discipline, accountability, resilience) with once-per-day keys |
| `test_planning.py` | 22 | Normal day respects budget, priorities and protected time; Dormant gets nothing; life quests stay inside a matching block; focus items never overlap; **randomised: 300 random days (and a one-off 5,100-day stress run) never schedule over protected time or beyond capacity or free time**; diversity across attributes; max per skill; low-energy trims and drops optional; challenge only with high energy; Minimum Clear options; zero focus time becomes a rest day; rest day; recovery after a gap and after a low-completion streak, ongoing recovery; capacity shrinks after a weak week; deadline and neglect reasons; learned estimates; nothing silently dropped (deferred with reasons); **DST day converts to the correct UTC**; overnight sleep and mid-day re-planning; invalid input; templates only for awakened, non-private, non-dormant skills |
| `test_feedback_insights.py` | 19 | Feedback validation (8 malformed cases); blockers required when not cleared; estimate-ratio EWMA and clamping; adaptations (raise, lower, hold difficulty; estimates up/down; lighter tomorrow; prerequisites; format change); insights respect priorities (Dormant never "neglected"); consistency, repeated difficulty, estimates, near-advance, stalled goals, deadline risk, over-capacity, steady weeks; daily reflection headline and recommendations |

Bugs the tests found and that are now fixed:
1. Minimum Clear offered a quest on a day with zero focus time. It's now a rest day.
2. Minimum Clear could choose a window shorter than the quest.
3. When two protected blocks overlapped, a life quest could be placed in the shared time. Life quests now only use host time that is clear of every other block and within waking hours.

## Planned suites (written as each milestone is built)

| Milestone | Suite | Validates |
|---|---|---|
| M1 | `integration/test_auth.py` | Setup only once, login, refresh rotation and reuse detection, logout, rate limit, CSRF on cookie writes, 401/403 |
| M1 | `integration/test_persistence.py` | Migrations up/down on a real Postgres; constraints (unique ledger key, single-credit evidence, checks); cascade delete |
| M2 | `integration/test_onboarding_status.py` | Atomic onboarding; Focus limit; radar from persisted data; attribute detail |
| M3 | `integration/test_quests_api.py` | Every lifecycle endpoint; invalid transitions → 409; `If-Match` conflicts; `Idempotency-Key` replay; **concurrent completion from two clients awards XP once**; rollover expiry, no backlog |
| M3 | `integration/test_planning_api.py` | Check-in → plan; protected blocks from the database; timezone boundaries (late-night requests, Asia/Kolkata vs UTC dates) |
| M4 | `integration/test_progression_api.py` | Completion transaction is all-or-nothing (injected failure → nothing persisted); levels, development, achievements, history snapshots |
| M5 | `integration/test_insights_ai.py` | Insights endpoint; AI disabled → deterministic fallback; AI timeout/outage/malformed output → fallback, nothing written |
| M6 | `e2e/` (Playwright) | Login → onboarding → goals in six attributes → plan → run quest → feedback → XP and development change → history → setback → recovery plan → restart containers → data intact; responsive at 390, 768 and 1440 px |
| M6 | security checks | Dependency audit, headers (CSP, HSTS via Cloudflare), no secrets in the frontend bundle, `display` scope leaks no private data |
