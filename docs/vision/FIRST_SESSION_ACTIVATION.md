# First session activation

**Vision ID:** `VISION-FIRST-SESSION`  
**Status:** draft, documentation only, 2026-11-10  
**Scope:** authenticated player landing after account initialization. This is not the public marketing landing page.

## The problem observed

`UX-OBS-2026-11-10-001` shows a new Level 1 player immediately after setup. The screen has five lane values at zero, one planned Money quest, and several navigation choices, but no visible explanation of what to do first, why the quest is the first move, how the pentagon relates to it, or what will unlock next.

The screen shows a player identity and selected focus lanes, but it contains no behavioral event history. We can truthfully say the player was shown this state; we cannot say which controls they clicked, what they understood, or why they stopped without the interaction contract in [INTERACTION_TELEMETRY_CONTRACT.md](../data/INTERACTION_TELEMETRY_CONTRACT.md).

## Diagnosis of the current product contract

The present implementation has a one-screen setup, then considers onboarding complete. It creates lane settings, skills, zero-value progress records and a planning decision; it has no persisted activation-stage, starter-campaign, tutorial-step or first-session interpretation model. Planning may materialize starter templates for selected lanes, but it does not create a guaranteed, sequenced teaching path.

The current Status page makes a planned quest row clickable, but it is visually a dense row rather than an explicit primary call to action. A new player must infer that opening it leads to `Start quest`. That is an interaction-affordance failure, not a player failure.

Evidence inventory:

| Observation | Current evidence |
|---|---|
| Setup ends in one atomic completion operation. | `frontend/src/pages/Onboarding.tsx`; `backend/app/services/players.py::complete_onboarding` |
| A player starts at Level 1 with lane values at zero. | `backend/app/db/models.py::PlayerProgress`; `AttributeProgress` |
| Starter quests exist but are planner templates, not a tutorial sequence. | `backend/app/domain/catalogue.py::STARTER_TEMPLATES`; `backend/app/services/planning.py` |
| A quest row can open a flow, but the Start action is inside that flow. | `frontend/src/components/QuestRow.tsx`; `frontend/src/flows/QuestFlow.tsx` |
| No interaction-event table or first-session activation state exists. | `backend/app/db/models.py` currently has planning decisions and sync events, not UI interaction events. |

## First-session promise

Within 60 seconds of arriving after setup, a new player must be able to answer:

1. **What am I doing now?** — one named starter mission, not a dashboard full of possibilities.
2. **Why this mission?** — it visibly connects to one selected lane and the player's stated direction.
3. **What counts as progress?** — a smallest honest completion condition, effort estimate and fallback.
4. **What happens next?** — a concrete starter-kit or level path, shown before action begins.
5. **Where can I change course?** — a calm “change this plan” control that preserves agency.

The goal is not maximum clicking. The goal is a clear first real action and an honest receipt for it.

## The required activation loop

```text
Initialization confirmed
        ↓
Act I: Choose the first real step
        ↓
Open one named micro-quest (5–10 minutes)
        ↓
Start or honestly defer it
        ↓
Record a real outcome
        ↓
See an immediate, explainable receipt
        ↓
Unlock the next tool or mission choice
```

### Act I: Ready your player

The landing screen must replace the generic dashboard emphasis with one persistent activation rail until the player has completed the first real quest or explicitly exits the tutorial.

| Step | Player action | Product response | Reward boundary |
|---|---|---|---|
| 1. See your route | Read the one-sentence lane explanation and see the selected lanes highlighted on the pentagon. | “Money and Workout are your current focus. This first mission grows Money.” | No XP for merely viewing. |
| 2. Choose a first step | Accept one default micro-quest or choose one safe alternative. | Show one primary action, at most two alternatives, expected effort and smallest valid completion. | No XP for clicking a choice. |
| 3. Set a next target | Optionally add a one-sentence near-term target or skip. | Add the target as context for later planning, with an explicit edit/skip control. | Unlock a planning tool or starter-kit marker, not core progress. |
| 4. Do the real step | Start, honestly complete, partially complete, defer or reschedule the micro-quest. | Record only the outcome supported by the player's evidence mode. | This is the first eligible core-XP event. |
| 5. Receive a receipt | Inspect exactly what changed and choose the next mission. | Show XP, coins, lane effect, reason, and the next unlocked choice. | No randomness or pressure loop. |

### The pentagon must become a map, not decoration

The five-lane pentagon is useful only if it has an immediate explanatory role:

- Highlight the selected focus lanes; reduce visual weight for dormant lanes.
- Draw or label the connection from the current starter mission to its lane.
- On first view, show one short label: “Complete real quests to build this lane. Workout and Health are separate: training and recovery move differently.”
- Selecting a lane must reveal its first available action, current tool and next unlock—not a generic score screen.
- Do not imply that a zero score is a personal deficit. It means “no evidence recorded yet.”

## Level 2 and starter tools

Level 2 must be earned from one small real action, not from clicking through setup. Goal creation, lane inspection and tutorial reading can unlock a **starter tool** (for example, a saved route card, a quest-choice token or a plan-edit affordance), but they must not fabricate real-world progress.

The calibration proposal is one first eligible mission that is:

- 5–10 minutes, player-chosen from their selected lanes;
- feasible without a connector, camera or private data;
- completable through an honest self-report, partial completion, defer or recovery-safe alternate;
- worth the exact XP needed to make the Level 1 → Level 2 transition visible, only after the completion policy accepts the outcome;
- paired with a non-random starter item whose effect is explicitly cosmetic or a transparent planning convenience.

The XP amount and outcome policy are unapproved until `DATA-CLV1-003` specifies the reward formula and anti-farming limits. Do not promise Level 2 from an interface mockup before that contract exists.

## Example for the observed focus pair

For a new player focused on Money and Workout, the page should lead with a single mission card rather than “Weekly money review” in a list:

> **Act I — First footing**  
> **Primary mission:** Open your banking app or notes and write one number: the money you can safely spend this week.  
> **Why now:** This gives your Money lane a real baseline.  
> **Time:** 5 minutes.  
> **Completion:** Save the number, or choose “I need a smaller step.”  
> **Next:** A simple route to your first Workout mission unlocks after the receipt.

This wording is an interaction example, not financial advice. It must offer a “choose a Workout first” alternative and avoid requesting bank credentials, transaction feeds or screenshots.

## Research-informed boundaries

Habitica publicly connects completing user tasks to XP, currency and unlockable gear. Duolingo routes a new learner from course/level selection directly to a first lesson. These support a clear action → receipt → next-action sequence, not a full dashboard before the first action. [Habitica](https://habitica.com/), [Duolingo first lesson flow](https://blog.duolingo.com/add-new-course/).

Couch Life will not copy punitive streak loss, purchase pressure or an endless engagement feed. The existing product vision remains authoritative: rest, partial completion and rescheduling are honest outcomes; sound or animation is confirmation, never a compulsion mechanic. See [PRODUCT_VISION.md](../PRODUCT_VISION.md#the-completion-loop).

Detailed sources and market-pattern interpretation are in [FIRST_SESSION_ACTIVATION_RESEARCH_2026-11-10.md](../research/FIRST_SESSION_ACTIVATION_RESEARCH_2026-11-10.md).

## Acceptance criteria for a later build

- A first-session recording makes the primary action visually obvious without reading the navigation.
- The player can open a micro-quest in one direct interaction from the landing screen.
- Before beginning, the player sees lane link, effort, valid completion, fallback and next unlock.
- The first real completion produces a receipt before the player is asked to plan anything else.
- A player can defer, change lane or exit the tutorial without losing progress or being shamed.
- At 390 px wide, keyboard and touch use are supported; sound/reduced-motion preferences are respected.
- Every activation-stage transition is represented by the deterministic interaction events in the telemetry contract.
