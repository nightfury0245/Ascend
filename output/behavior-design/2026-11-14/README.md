# Behavior design V1 evidence

Canonical [research-to-build plan](../../../docs/research/BEHAVIOR_DESIGN_UNIFIED.md) · [release](../../../docs/versions/BEHAVIOR_DESIGN_V1.md).

- [OLE full backend build/test log](build-and-tests.log): 272 passed, one dependency deprecation warning. Destructive fixtures used only `player_test`.
- [Frontend tests](frontend-tests.log): 33 passed; [production build](frontend-build.log) passed, including the final compact saved-plan view.
- [Live smoke](live-smoke.json): model tables/columns matched, existing quest plan read worked without creation; live calling off/provider absent.
- [Browser check source](browser-smoke.js) and [CLI run log](browser-smoke.log): actual OLE-built assets, synthetic intercepted API responses only. Immediate Start, lazy optional plan, keyboard cue, save/reload/remove, no game/call actions. This is UI evidence, not a real-user DB test.
- [Desktop screenshot](start-plan-desktop.png), 1280×900; [mobile screenshot](start-plan-mobile.png), 390×844. No horizontal overflow; the long modal scrolls vertically.

Backup, restore-copy/live schema checks and original player/quest counts are recorded in the canonical plan and OLE runbook. No real-user plan was created, no model was called for the deterministic plan, no call was placed and no XP was issued. Human benefit/opportunity-based outcomes remain untested.

The initial `behavior-source.tar` preceded compact UI refinement. `behavior-source-final.tar` and `source-manifest.json` identify the final calling-independent feature files. They are local snapshot artifacts, not Git commits. Source PDFs remain external; source Markdown and hashes are under `docs/research/source/2026-11-14_behavior_design_guides`.
