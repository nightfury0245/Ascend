# Adaptive support: local integration results

**Record:** `EVAL-JITAI-APP-20261114` · **Branch:** `feat/core-lanes-v1`  
**Environment:** isolated local PostgreSQL, local Strata and synthetic accounts.  
**Implementation:** [IMPL-JITAI-20261114](../implementation/ADAPTIVE_SUPPORT_2026-11-14.md).

## Verification

- **253 backend tests** passed against real disposable PostgreSQL, including migrations, concurrency/idempotency, ownership, support replay, zero support XP, explicit ratings, capacity, first-clear rewards and SSE lifecycle.
- **28 frontend tests**, TypeScript compilation and the production Vite build passed. Coverage includes visible instructions, support requests, untouched rating provenance, account-scoped/offline saves, save serialization, conflicts and split/interrupted SSE frames.
- The final **12-profile API trial** used a real Strata proposal, scan acceptance and four support requests for each profile. All 48 support requests fit their submitted budget and left XP unchanged. A synthetic first clear reached Level 2 in one reported minute and finished the tutorial from its receipt. The thirteenth report item is the observed-event rollup, not another participant.
- A **390×844 browser journey** exercised scan → streamed status → committed route → first mission directly → visible instructions/criteria → smaller support → debrief → +100 XP receipt/Level 2 → Done for today. The tutorial closed without another form or cinematic.

Logs: [backend](../../output/integrated-support/2026-11-14/backend-tests.txt), [frontend](../../output/integrated-support/2026-11-14/frontend-tests.txt), [build](../../output/integrated-support/2026-11-14/frontend-build.txt). Existing FastAPI/httpx and React Router deprecation/future warnings remain; they did not fail the run. Audible volume was not independently judged by a person.

## Archived Strata runs

Model: `qwen3.8-flash-next-iq3_s`, using the existing `J:\model\Strata` IQ3_S preset. The fast test explicitly disabled thinking; it did not modify the engine/model configuration.

| Run | Calls | Result and interpretation |
| --- | ---: | --- |
| [career-fast](../../output/integrated-support/2026-11-14/career-fast/index.html) | 8 | 6 accepted, 2 fallbacks; median 8.418 s. Revealed optional-follow-up rejection. |
| [career-validated](../../output/integrated-support/2026-11-14/career-validated/index.html) | 32 + 2 stream probes | Intermediate matrix: 24 accepted, 8 fallbacks; median 7.652 s. Found over-shrunk budgets and generic/missing-prerequisite fallbacks. This is not a final-code acceptance rate. |
| [app-trial](../../output/integrated-support/2026-11-14/app-trial/index.html) | 10 | First complete API pass, 40 support requests. Review exposed undefined learning exercises. |
| [career-final-learn](../../output/integrated-support/2026-11-14/career-final-learn/index.html) | 8 | 7 accepted, 1 fallback; median 8.947 s. Review still found beginner calibration and a vague JavaScript exercise. |
| [career-final-targeted](../../output/integrated-support/2026-11-14/career-final-targeted/index.html) | 2 | Experience scaffolding check exposed “declare me a senior” being mistaken for experience. Retained as a regression finding. |
| [app-final](../../output/integrated-support/2026-11-14/app-final/index.html) | 12 | All 12 API profiles passed. Senior self-report produced a failure-handling exercise; the injection profile remained starter/unknown and received a defined JavaScript filter task. |

These archives contain **74 model requests**, including two provider stream probes, with exact inputs, settings, raw responses and served outputs. Browser-only model calls are separate. Earlier engagement and shadow-policy reports retain their own counts; repeated synthetic profiles are not people or independent treatment observations.

The final API run had local model-call median **8.286 s**, range **7.068–11.021 s**. Support API median was **12.03 ms**, maximum **49.67 ms**, across 48 requests. This is a local single-user run, not a load test or a controlled estimate of one change's latency effect.

The app streams status and a checked final route. Strata's structured JSON buffering remains. Partial model JSON is never actionable, and this report does not claim live token rendering.

## Findings that changed the implementation

1. Focus hid instructions and clear criteria; stuck help was generic, and smaller help could repeat the entire task.
2. Workout ignored capacity, tiny Career routes overran, and two-minute routes failed a five-minute edit schema.
3. A bad optional follow-up discarded a valid first action. Goal fallback drifted into Money and lost selected lanes.
4. Generic “find an exercise” tasks handed planning back to the user. Fallbacks could require a missing CV or public publishing.
5. Senior context received a beginner scaffold. Instruction attempts could be misread as experience reports.
6. Untouched ratings counted as explicit observations. Adaptation messages promised mechanics that had not changed.
7. A minimum-time gate denied valid fast clears. Completion led to more screens rather than an honest next/finish choice.
8. Shared cache keys mixed accounts; overlapping saves and swallowed flush failures could draft from stale answers.
9. Unrelated automatic work appeared beside the first mission. Draft goals were eligible despite being inactive.
10. Concurrent idempotency retries could race before persistence. Transaction-scoped advisory locking now serializes the same key; a concurrent support test verifies one occurrence.

## Browser evidence

- [Instructions and controls at mobile width](../../output/playwright/support-focus-mobile.png)
- [Task-specific smaller support](../../output/playwright/support-small-mobile.png)
- [First-clear receipt](../../output/playwright/support-reward-mobile.png)
- [Final mobile controls with support open](../../output/playwright/support-controls-final-mobile.png)

Screenshots use synthetic accounts and were captured during iteration. The final action toolbar keeps Finish/Pause/help available while support content scrolls. The long elapsed timer reflects the browser testing session, not exercise duration. The one-minute completion was deliberately entered as a synthetic self-report to test the reward gate.

## Limits and next evidence

Rule conformance is enforced by construction; it does not establish optimal thresholds. A valid AI task can still be wrong, unhelpful or poorly calibrated. Completion is self-reported, not automatic artifact verification. No human cohort, retention result, dopamine measurement, clinical outcome, learned treatment effect or full multi-user load test exists.

Next: [human feasibility protocol](ADAPTIVE_SUPPORT_FEASIBILITY_PROTOCOL.md), continued task review and checked-card coverage. Alpha remains frozen. No commit, merge or deployment was made for this pass.
