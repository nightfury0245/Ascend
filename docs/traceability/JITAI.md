# JITAI prototype traceability

**Record:** `RESEARCH-JITAI-20261114`  
**Status:** foreground app integration implemented locally; no scheduler or learned policy. Current record: [IMPL-JITAI-20261114](../implementation/ADAPTIVE_SUPPORT_2026-11-14.md). The original shadow comparisons below remain historical evidence, not a production experiment.

| ID | Requirement | Implementation | Verification | Release state |
| --- | --- | --- | --- | --- |
| `REQ-JITAI-001` | Decide availability before support type; permit silence. | `app/domain/jitai.py:decide` stage 1 | Quiet/busy/background/snooze/permission/cap/cooldown unit tests; live context matrix. | local prototype |
| `REQ-JITAI-002` | Fit support to available time and actually change its format/content. | Checked task-card variants and stage 2 | 210-context time/replay matrix; explicit low-rating/default-rating tests; guided/stretched variants. | local prototype |
| `REQ-JITAI-003` | Models cannot override policy, checked mechanics, stats or rewards. | `consistent_proposal`; pure decision data; canonical hybrid output | Renderer override rejection; no reward fields; raw model proposals retained separately. | local prototype |
| `REQ-JITAI-004` | Every decision is replayable and inspectable. | Migration `0006`, `SupportDecision`, owner-scoped support API; unique occurrence ID plus stable fingerprint | Integration replay, idempotency, ownership, export and protected-downgrade tests; raw app reports. | integrated locally |
| `REQ-JITAI-005` | Do not claim learned personalization or human efficacy from synthetic tests. | Fixed policy and explicit outcome limits in research record | No trainer, bandit, notification dispatcher or clinical model in this prototype. | prospective pilot required |
| `REQ-JITAI-006` | Reuse app state and explicit feedback without new onboarding burden. | `services/support.py`, explicit feedback fields; budget source and recent history references | Default/explicit rating, time-source and actual-task tests. No inferred energy from a smaller-step request. | integrated locally; no sensed availability claim |

Authority and measurements: [research and local trial](../research/JITAI_RESEARCH_AND_LOCAL_TRIAL_2026-11-14.md).

Current paths: `POST/GET /quests/{id}/support`; Focus shows criteria and support; Strata drafts Career routes through a separate validated boundary. Availability, task duration and rewards are not delegated to the model. Requirements 001–003 now also have app-flow coverage in `test_support_api.py`, `quest-support.test.tsx`, `test_loop_guards.py` and the integrated trial. Silence/quiet/background behavior remains tested in the pure policy; the app has no background notification path.
