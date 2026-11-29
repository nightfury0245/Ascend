# JITAI local experiment: all inputs and outputs

Completed 2026-11-14 (Asia/Kolkata). **84 real Strata calls**, two repeated 28-context matrices, 112 decision records. All inputs are synthetic. No notifications or real-player changes occurred.

- [Research, results and implementation boundary](../../docs/research/JITAI_RESEARCH_AND_LOCAL_TRIAL_2026-11-14.md)
- [Initial comparison: full transcripts](2026-11-14_shadow01/index.html)
- [Clarified comparison: full transcripts](2026-11-14_shadow02/index.html)
- [Initial machine-readable summary](2026-11-14_shadow01/summary.json)
- [Clarified machine-readable summary](2026-11-14_shadow02/summary.json)

The context-aware Strata baseline receives the full policy specification and the same task card. The hybrid applies a fixed JITAI policy first and skips model calls when no intervention or only acknowledgment is needed. Each HTML transcript links to its individual JSON file with context, exact request, raw response, canonical decision, served plan and checks.

The clarified run matched the proposed action contract in 20/28 Strata-only cases and 28/28 guarded cases. Both met the supplied duration limit in all cases. Mean end-to-end times were 6.096 and 2.463 seconds, respectively; the guarded workflow made 14 rather than 28 model calls for this fixture mix.

These are software-contract checks. The guarded score is enforced by construction and does not establish that the policy improves human behavior. This is a fixed-rule JITAI prototype, not a trained RL/pJITAI system. The canonical checked steps remain authoritative; model rationale is only a shadow proposal.

The prototype lives in `backend/app/domain/jitai.py`; tests in `backend/tests/unit/test_jitai.py`; runner in `backend/tools/evaluate_jitai.py`. The complete backend unit suite passed 146 tests. User-facing integration and a prospective pilot remain pending.
