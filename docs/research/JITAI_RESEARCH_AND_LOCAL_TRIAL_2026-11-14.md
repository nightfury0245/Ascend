# JITAI for Ascend: research and local prototype

**Record:** `RESEARCH-JITAI-20261114`  
**Date:** 2026-11-14, Asia/Kolkata  
**Status:** local prototype and two synthetic comparisons completed; not deployed.

**Later integration:** this document preserves the original research/prototype results and proposed boundary. The operator subsequently authorized local integration. See [current implementation](../implementation/ADAPTIVE_SUPPORT_2026-11-14.md) and [new test evidence](ADAPTIVE_SUPPORT_INTEGRATION_RESULTS_2026-11-14.md); the API/Focus work described as pending below has now been implemented locally. No human efficacy claim or production deployment follows from that change.

## Recommendation

Use JITAI as the support-selection layer between current context and the Director. It should decide whether support is appropriate and choose its amount/type before generating text. Start with explicit, replayable rules and checked task mechanics. Add learned personalization only after Ascend has suitable longitudinal outcome data.

The first implementation is `backend/app/domain/jitai.py`. It uses no GPU, database, notification service, contacts, financial messages or medical inference. It returns a versioned decision, reason, duration and actual support steps. Strata can supply a draft rationale; the fixed policy and task mechanics retain authority.

## What the research supports

### The exact 2026 paper

Park and colleagues, published 8 August 2026 in *npj Digital Medicine*, propose a two-stage offline-RL method using a six-week micro-randomized trial with 190 participants. It considers intervention timing and type, targeting next-day change in a depression/anxiety/stress composite. Their learned policy had higher estimated value than comparison policies under fitted-Q evaluation and other off-policy estimators. The authors explicitly describe the findings as hypothesis-generating and requiring prospective validation. This is not proof of real-world superiority, a dopamine effect, or effectiveness across all of daily life. [Publisher abstract](https://www.nature.com/articles/s41746-026-03086-3)

The available publisher page is an early accepted manuscript. Full-methods PDF access failed in this research session; no effect-size numbers, code, clinical data or learned parameters from that study are reproduced here.

### Foundational JITAI framework

The framework specifies six elements: distal outcome, proximal outcomes, decision points, support options, tailoring variables and decision rules. Adapting to changing context does not itself require RL. Choosing to provide nothing is a meaningful option when support would interrupt or offer little benefit. [Nahum-Shani et al., design principles](https://pmc.ncbi.nlm.nih.gov/articles/PMC5364076/)

### Prospective evidence and habituation

HeartSteps tested contextually tailored activity suggestions in a six-week micro-randomized trial with 44 adults. Walking suggestions increased the subsequent 30-minute step count by 24% on average (p=.02); the pooled effect across suggestion types was 14% (p=.06). Effects weakened with time, and anti-sedentary suggestions had no detectable effect on that outcome. This supports testing timing and type separately, including habituation, rather than assuming that more prompts keep helping. [Original trial abstract](https://pubmed.ncbi.nlm.nih.gov/30192907/)

### Learning objectives and burden

Oralytics' reward-design work uses a contextual-bandit approach suited to sparse, noisy observations, with a cost for burdensome messaging. It emphasizes the desired behavior's quality and future responsiveness. For Ascend, the design inference is to optimize useful outcomes while limiting interruption, rather than maximizing messages, screen time, clicks or XP. The prototype is independently written; it does not reuse their algorithm or clinical parameters. [Original reward-design paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC10457015/)

The pJITAI Toolbox describes an additional personalization mechanism using RL. Our prototype does not yet learn its rules; it is a context-personalized JITAI, not a trained pJITAI. [University of Michigan project](https://d3c.isr.umich.edu/d3c_project/no-code-platform-for-creating-personalized-adaptive-mhealth-interventions-using-reinforcement-learning/)

## Ascend's proposed contract

The following is our product design, not a protocol copied from a clinical paper.

| Component | Ascend v1 interpretation |
| --- | --- |
| Long-term objective | Sustainable, useful progress in the player's chosen lane. |
| Near-term outcome | A suitable task unit completed with an observable result; optional explicit usefulness/effort feedback. |
| Decision points | Task-support entry, explicit stuck request, recorded completion, or an opted-in foreground suggestion. |
| Context | Known available minutes, explicit energy/feedback, current task, permission/snooze/quiet state, prompt count and cooldown. No inferred mental state. |
| Support options | Nothing; continue; smaller step; worked example; alternate format; bounded stretch; acknowledge and stop. |
| Rules | Availability first, then an explainable support choice with hard time bounds and checked mechanics. |

No new survey is required for this prototype. A future adapter should reuse context already supplied in the app and mark missing or stale information explicitly. Default engagement ratings are excluded from personalization.

Withholding optional coaching must never hide, cancel or lock the user's existing quests. In-app task-view entry and passive suggestions are distinct; device notification silence must not be blindly treated as a request to suppress user-requested help. Availability flags need clear source semantics in the eventual UI adapter.

## Implemented local behavior

- Background, quiet, busy, snoozed or missing-current-context states withhold support. Passive suggestions require permission. Unknown is not interpreted as distress or low motivation.
- Unsolicited entry/passive suggestions have a two-per-day cap and 30-minute cooldown. These are **prototype product constants**, not research-established optimal thresholds.
- A requested stuck response bypasses unsolicited-prompt caps, while retaining availability/safety checks. It supplies a real worked example, not a claim that one will be added later.
- Low energy or limited time chooses the actual smaller task steps. Two explicit low engagement ratings change the actual format. Two explicit easy clears permit a bounded stretch if time fits.
- Recorded completion gets acknowledgment with no new work automatically assigned. Reopening already completed work does not repeat its acknowledgment.
- Five checked support cards cover Career, Money, Relationships, Workout and Health. Workout only uses an existing saved routine; it adds no movements or intensity. These cards demonstrate policy plumbing, not an exhaustive task library or treatment protocol.
- Decision content is deterministic for the supplied context and carries its hash/version. An eventual event ledger must also record a unique occurrence ID, timestamp, input provenance and freshness. The stable decision fingerprint is not a unique event ID.
- Strata's renderer may add a rationale in shadow output. It cannot change the chosen action, minutes or exact checked steps. Untrusted rationale is not executed, and this prototype serves the canonical decision.

## What the comparison measures

`backend/tools/evaluate_jitai.py` runs 28 labelled synthetic contexts. A context-aware Strata baseline receives the complete policy specification and same task card. The hybrid first runs the deterministic policy, skips model calls for no-support/acknowledgment, and asks Strata for bounded rationale on the remaining cases.

Both variants save every context, expected action, request, raw response, canonical decision, served result, latency and check. The labels are our proposed product contract. Matching them demonstrates software conformance; it does not establish that the contract improves human outcomes. Hybrid conformance is intentionally enforced by construction.

The initial comparison (`shadow01`) revealed ambiguity between task-view entry and passive notifications. A clarified full comparison (`shadow02`) is retained separately so the final result does not rely on an avoidably weak baseline. All data are synthetic; there are no notifications, player writes, XP changes or clinical interventions.

Unit tests include replayability, cross-lane time bounds, quiet/permission/cooldown gates, explicit-versus-default feedback, actual format changes, worked help, bounded stretch, saved-routine requirements and renderer override rejection.

## Results from real Strata calls

Two runs each cover the same 28 synthetic contexts. Each run makes 28 context-aware Strata decisions and 14 optional renderer requests after the fixed policy: **84 live model calls total**, with 112 decision records including the no-model cases. These are repeated scenarios, not 84 people.

| Run / approach | Proposed-action contract matched | Within supplied time | Model calls | Mean end-to-end seconds | p95 seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initial: Strata only | 20/28 | 28/28 | 28 | 5.743 | 8.309 |
| Initial: policy then Strata | 28/28 | 28/28 | 14 | 2.655 | 7.886 |
| Clarified: Strata only | 20/28 | 28/28 | 28 | 6.096 | 7.062 |
| Clarified: policy then Strata | 28/28 | 28/28 | 14 | 2.463 | 5.212 |

The fixed policy's decision stage alone took under 1 ms in the clarified matrix. End-to-end hybrid timing includes optional model rationale for applicable cases; silence/acknowledgment skip the model. The 50% call reduction is specific to this deliberately balanced fixture mix, not a production forecast.

The first prompt sometimes withheld useful task-view support by treating entry as passive. Clarifying entry corrected that but the second run still violated other declared rules: quiet/background/stale states, cooldown/daily caps, two smaller-step choices, and repeated acknowledgment. One rationale explicitly concluded that the action should be `none` while the JSON action remained `acknowledge`. Explanatory prose is not evidence that a model enforced its policy.

Both approaches respected the tested minute budget; the result is not a claim that Strata universally overruns time. The hybrid's 28/28 conformance is enforced by construction, so it validates the guard and wiring—not the human value of the selected policy. Each run rejected one renderer response under its bounded-copy contract and retained the checked steps.

**Assessment:** useful enough to retain as an experimental engineering layer. It provides fast, replayable control over timing, context and actual support changes. It has not established an improvement in task completion, dopamine, retention, mental health or individual treatment response. No reinforcement-learning model was trained.

The backend unit suite passed **146 tests**, including 27 JITAI-specific tests and an exhaustive 210-context time/replay matrix within those tests. No database migration or live-user intervention was run.

Full inputs/outputs: [initial comparison](../../output/jitai-evaluation/2026-11-14_shadow01/index.html), [clarified comparison](../../output/jitai-evaluation/2026-11-14_shadow02/index.html). Reproduce from `backend` with `python tools/evaluate_jitai.py --output ../output/jitai-evaluation/NEW_RUN` while local Strata is serving.

## Learned personalization: next evidence required

There is no fitted-Q model, online bandit or claim of learned personal efficacy in this implementation. Training an RL policy on LLM-generated ratings would mostly teach it the simulator's assumptions. Existing clicks and default ratings also cannot supply credible causal intervention values.

Before learning is enabled, define and collect:

1. A decision-point event with context source/freshness, available support set, selected support, policy/model/task version and known selection probability.
2. A prespecified observation window and actual outcome. Keep an absent observation distinct from a failed task; track capture reliability and explicit feedback separately.
3. A burden measure, stop/opt-out behavior and intervention-free control observations. Keep the learner's utility separate from the XP/coin economy.
4. Consent and retention for a small, user-visible feasibility pilot. Randomize only within eligible, safe app-support options; unavailable situations never enter exploration. Keep the underlying goal, reward and workload comparable.
5. A prospective comparison before claiming improvement. Measure useful completion, explicit effort/usefulness, interruption rate and voluntary return; model judges can review text quality but cannot substitute for human response data.

This prototype addresses the timing/type part of [the prior loop audit](STRATA_ENGAGEMENT_EVALUATION_2026-11-14.md). It does not resolve the existing Focus screen hiding task instructions; user-facing benefit still requires the working-screen integration and a real pilot.

## Integration boundary

The policy is deliberately not connected to a production API or scheduler yet. The next adapter must read trusted, fresh state; default passive permission to false; respect the existing AI-use preference separately; and obtain recent feedback with an explicit-input marker. Existing feedback rows do not identify whether the user actively selected the rating, so they must not all be backfilled as explicit.

Render the checked steps immediately in Focus and use the selected support on the same quest. Do not create new reward-bearing quests for every coaching prompt. Provide a separate unique event ID for each decision occurrence, alongside the replayable decision fingerprint. Keep the default rollout in shadow mode and compare what the policy would have done before any user-facing pilot. Thresholds and eligible support options require product/usability review; permission gates remain outside a learner's authority.
