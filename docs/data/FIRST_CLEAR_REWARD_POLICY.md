# First real mission reward

**Decision:** `DEC-ACT-002` / `DATA-CLV1-003-A`  
**Date:** 2026-11-14, Asia/Kolkata  
**Status:** implemented locally; deployment pending.

**Integration correction, 2026-11-14:** the minimum-minute/start-timer gate was removed. [Current implementation and evidence](../implementation/ADAPTIVE_SUPPORT_2026-11-14.md). A useful fast completion can qualify; elapsed time is not proof of completion.

This closes the Level 1 to Level 2 slice of the reward contract. Coins, equipment, loot and later progression balancing remain separate work.

## Rule

A player's assigned activation mission qualifies when it is fully cleared and creates eligible quest evidence. Starting the timer or spending a minimum number of minutes is not required. Completion and time are user reports; this does not claim sensor or independent artifact verification. Partial and unsuccessful attempts do not receive the first-clear bonus.

The ordinary quest XP is awarded normally. In the same completion transaction, a player-only bonus is calculated as `max(0, level_base - current_total_xp)`. With the default configuration, that tops the player up to 100 total XP and Level 2. It adds no attribute XP or skill evidence of its own. A player already at that threshold receives no top-up.

The ledger key `activation:first_clear` is unique per player. Completion locks and the existing idempotency rules prevent repeated awards. The receipt labels this separately as **First real mission · Level 2**. This bonus must not trigger the daily-clear celebration.

## Eligible starter actions

- Career: the accepted scan route's first action, such as giving a timed interview answer or publishing a small portfolio change.
- Money: review, classify and total three recent purchases privately; the smaller action reviews one.
- Relationships: send a message; the smaller action still sends a short hello.
- Workout: five easy minutes of movement, or the smaller movement version.
- Health: take a screen-free break; the smaller version is two minutes.

The old `activation.career`, `activation.money` and `activation.health` templates are retired. Their existing quests cannot start or complete, and the correction command reverses their positive ledger awards with append-only reversal entries. Existing history is retained.

## Home screen

Before the first focused scan, show the radar and one scan CTA as the main surface. Hide the duplicate mobile identity strip, North Star strip and empty Today panel until there is a route. After accepting a route, show its real mission alongside the radar, with its time, completion criteria and Level 2 promise.

## Release and recovery

Migration `0005` now archives the original Career drafts before transforming them. A clean downgrade restores their original data and proposals. If the new schema has received CVs, setup events, reward corrections, the first-clear reward, planning preferences, or changed Career drafts, downgrade refuses before deleting anything. Use a forward fix or restore a verified pre-deployment backup instead.

This is an amendment to the currently unreleased migration file. Verify the target database revision and backup before applying it. An environment that already applied an earlier version of `0005` needs a separate forward migration; do not stamp or reapply it blindly.

## Evidence

- Backend: `tests/integration/test_activation_correction.py` checks the valid clear, partial, unsuccessful, under-minimum and duplicate completion cases, retired templates, exact draft restoration, and refusal to delete live corrections.
- Frontend: `src/__tests__/status.test.tsx` and `activation.test.tsx` check the radar entry, one CTA and absence of the empty Today panel.
- Local disposable PostgreSQL 13: full backend suite passed (195 tests).
- Frontend: 20 tests passed; production build passed.
- Browser: 1440×1000 desktop and 390×844 mobile checked; screenshot evidence in `output/playwright/activation-desktop.png` and `activation-mobile.png`.

The counts above record the earlier reward pass. Current tests, live Strata inputs/outputs, status streaming and telemetry rollups are recorded in [the integration results](../research/ADAPTIVE_SUPPORT_INTEGRATION_RESULTS_2026-11-14.md). Deeper CV experience parsing, the loot economy and human efficacy validation remain outstanding. No Alpha or OLE deployment was performed.
