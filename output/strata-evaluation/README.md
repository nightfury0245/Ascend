# Ascend: Strata test inputs, outputs and findings

Completed 2026-11-14 (Asia/Kolkata): **129 real local model requests + 130 deterministic loop probes**. All profiles are synthetic. No production player data, deployments or reward changes were involved.

Read the [full findings and implementation priorities](../../docs/research/STRATA_ENGAGEMENT_EVALUATION_2026-11-14.md).

## Every model input and output

| Report | Contents | Requests |
| --- | --- | ---: |
| [Main batch](2026-11-14_batch01/index.html) | Current prompt vs longer experimental prompt across 32 Career profiles; eight goals; four structured streams | 76 |
| [Matched fast experiment](2026-11-14_fast01/index.html) | Eight learning-skill profiles, thinking explicitly disabled, current vs compact prompt; two unbuffered streams | 18 |
| [Full compact-prompt matrix](2026-11-14_v3_full/index.html) | All 32 Career profiles using the compact one-quest/no-thinking experiment | 32 |
| [Warm repeats](2026-11-14_warm01/index.html) | Three identical inputs to check cache timing and output repeatability | 3 |

Each report contains exact requests, raw model responses/reasoning, what Ascend actually serves, latency, token usage, review flags and rejection reasons. Individual JSON files are linked from each transcript. Prompt and request settings are retained so the experiments are inspectable.

## Deterministic input/output probes

[All 130 probes](2026-11-14_batch01/loop-probes.json): 96 Workout combinations, nine reward previews, six skill progression steps, five validator boundary cases, six Career capacity cases and eight targeted goal-routing phrases.

## What the evidence says

- The current Career prompt is operational: 32/32 valid AI routes, median **16.889 seconds**. The longer experimental prompt worsened acceptance to 29/32 and latency to 18.898 seconds.
- The compact/no-thinking experiment reached **8.322 seconds** median across the same 32 profile definitions. It is not approved as a product fix: schema-valid outputs can still be generic or technically wrong.
- Instructions and completion checks are saved but disappear from the Focus screen used by Act I. “I'm stuck” shows generic tips rather than asking the Director for task-specific help.
- All 96 ten-minute-capacity Workout probes generated 20–35-minute sessions. Low-capacity Career fallbacks can also overrun the budget.
- A model skill-key typo caused a wind-down goal to fall back to Money. Seven of eight targeted fallback phrases also routed to the wrong expected lane.
- Structured JSON streaming is buffered by Strata: the four probes delivered visible content only at the end. Unbuffered/no-thinking probes showed raw content earlier, but the final quest still needs validation before use.
- The app needs an immediate useful result, honest progress feedback and a contextual next action. The existing mastery radar barely moves after an initial completion, and several announced adaptations are only logged.

These tests identify product and engineering failure points. They do not measure user dopamine or prove a retention improvement. The experimental prompts are confined to the test harness.

Reproduce the runs using [the evaluation tools](../../backend/tools/README.md). The backend unit suite passed 119 tests during this pass.
