# Coming back to Ascend (schema 0013)

**ID:** `IMPL-RETURN-001` · **Date:** 2026-12-08, Asia/Kolkata · **Status:** built and tested; **not deployed to any stack, not committed**.

Operator request: get the open action items done. This covers the parts of "Activity feedback, reports, and returning to Ascend" in [CURRENT.md](../todo/CURRENT.md) that need no outside account or owner decision.

## What it does

| Feature | Behaviour |
|---|---|
| Showing-up streak (CP-23) | One count per local date with a cleared quest of 2+ logged minutes or a finished Daily five. Rest days and breaks hold the run without adding to it. No XP. "Seven Suns" uses the same rule (longest run of 7). |
| Repair (CP-24) | A counting day within 48 hours of a missed day keeps the run, at most once per 7 days. One quiet line on Status; a broken run is never shown as 0. |
| Tomorrow card (CP-22) | After today's plan is finished, or from 7 pm. Runs the real rollover and planner in a database savepoint and undoes it. Keep puts the quest in tomorrow's plan; Swap offers up to two others. A missed suggestion lapses; the player's own quest returns to the pool. |
| Take a break (CP-26) | Player settings: 3 days, 1, 2 or 4 weeks, or until I'm back. Rest plans, no entry prompts, no phone calls, no lane warnings, no Recovery mode afterwards. Help the player asks for and in-app calls they start still work. |
| Welcome back (CP-26) | After a break, or 14 days without activity: one quest, no numbers about what was missed. |
| Weekly review | Chronicle → Week: what moved, what got in the way, notes to carry forward, logged minutes by lane against the week before. |
| Goal recap | Main quest page: outcomes, logged minutes, blockers, next step. |

Code: `domain/streak.py`, `services/returning.py`, `services/planning.py`, `services/views.py`, `components/Returning.tsx`. The streak is computed from records, so retries cannot add a day. Migration 0013 adds `breaks`, `tomorrow_pins` and `day_summaries.rest`; both tables are in export and account deletion.

## Validation

- Backend on OLE `player_test`: 332 passed, none skipped. Frontend: 56 passed; production build passes.
- Browser, with made-up data on a throwaway OLE backend (removed afterwards): streak, Swap/Keep, week view, goal recap, starting a break, welcome back (the last three at 375 px).
- Migration 0013 ran on an empty database only. It has not been rehearsed on a copy of real data.

## Limits

- The 2-minute minimum is the same for everyone until CP-07 exists.
- Keep guarantees a planner boost, not first place in the day.
- Once kept, tomorrow's quest can't be swapped from the card.
- The weekly review is on demand. The coach's proposed change for next week (CP-28) is not built.
- The proposals' telemetry events are not built, apart from break started/ended and tomorrow kept.
