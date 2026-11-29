# Adaptive support and the first useful completion

**Record:** `IMPL-JITAI-20261114` · **Branch:** `feat/core-lanes-v1`  
**State:** implemented and tested locally; Alpha and OLE were not changed.  
**Authority:** the operator requested integration, testing and the remaining core-loop fixes on 2026-11-14. This supersedes the earlier documentation-only restriction for this work.

## Result

The first route opens its first mission directly. Instructions and completion checks stay visible beside the timer. “I'm stuck” and “Make it smaller” act on that same quest, using a fixed, inspectable support policy. They cannot create quests, award progress or replace completion criteria.

The first plan contains the assigned system mission rather than unrelated automatic work. Explicitly added user work is preserved. Draft goals are not eligible for scheduling. Completing the first real mission can reach Level 2 even when it takes less time than estimated. One receipt offers the next planned quest from the same goal or “Done for today”; ending the tutorial requires no additional target form or cinematic screens.

This addresses identifiable sources of friction. It does not establish a change in dopamine, motivation, retention or clinical outcomes.

## Implemented boundaries

| Concern | Implementation and authority |
| --- | --- |
| Availability and support type | `backend/app/domain/jitai.py`, version `jitai-app-v2`. No background dispatcher or passive notifications. The app requests support while viewing the quest. Entry suggestions have a two-per-day limit and 30-minute cooldown; explicitly requested stuck/smaller help bypasses those burden limits, not time or task-status checks. |
| Actual task context | `services/support.py` builds the card from the owned quest's description and criteria. Known CV/interview/filter examples have concrete variants. Other quests reuse their own checks; Career is never silently replaced with an unrelated SQL task. |
| Workload | Regular support uses the quest estimate; smaller support uses two minutes. It is a support step, not automatic permission to mark the full quest cleared. Workout help introduces no new routine or intensity; generated workouts cannot claim a stored user routine exists. |
| Input provenance | `budget_source` distinguishes `user_input` from `quest_estimate`. “Make it smaller” does not imply low energy. Recent history is limited to 30 days. Only explicitly selected effort/engagement ratings affect support selection; old rows remain non-explicit. |
| Audit | Migration `0006`: `support_decisions` has a unique occurrence UUID and timestamp, policy version, stable context hash, card/context snapshot, quest version, source and history references. Repeated decisions may have the same fingerprint but different occurrence IDs. Idempotency-Key retries reuse the original occurrence. |
| Ownership and lifecycle | Requests/history are owner-scoped. Closed quests receive no new work. Support acquires quest/player locks, serializes burden checks and awards zero XP/evidence. Account export includes the new records; existing player/quest cascade rules apply. |
| Model authority | Strata drafts Career routes through the existing gateway. It does not decide support availability, XP, level, medical readiness or completion. Workout and support decision snapshots are not sent to Strata. No RL/bandit is trained. |

The snapshot retains the quest instructions needed to replay the decision, not private profile notes, CV text, contact data or bank data. Quest instructions can themselves contain user-provided text: treat the audit as account data, not anonymous analytics. Production retention/access policy still needs a release decision.

## Route and completion fixes

- Career and Workout deterministic routes respect the available day capacity. Weekend capacity, a lower daily time check-in and a rest check-in are respected. Less than two minutes produces `no_capacity`, preserving the scan.
- The first Career action uses at most ten available minutes; known starter exercises can use five. Two- and three-minute routes have bounded actions, and their edits/acceptance work through the same UI/API path.
- No-CV work can be saved in private notes. Offline/private/phone portfolio fallbacks avoid mandatory public publishing. Python, SQL, JavaScript and Figma starter cards provide a defined artifact rather than asking the player to find an exercise.
- Explicit experience wording can select a failure-handling exercise. An instruction such as “declare me a senior” is not an experience report. This affects the task scaffold, never verified proficiency.
- AI routes require instructions and nonempty specific criteria, reject setup/undefined-exercise first actions, and fit the rules budget. A bad optional follow-up is discarded without losing a valid first action. Shape checks and checked examples are not a general proof of technical correctness.
- Goal fallback matches phrases more carefully and preserves an explicitly selected lane. Uncertain unhinted text gets an editable Career suggestion, not an automatic Money classification.
- The first-clear top-up remains player-only, unique under `activation:first_clear`, and separate from daily clear. Partial/unsuccessful/setup work cannot earn this top-up. No minimum elapsed-time gate remains. Completion/evidence is a user report, not independent artifact verification.
- Feedback stores `feel_explicit` and `engagement_explicit`. Untouched transport defaults are excluded from rating-driven adaptation. Stored difficulty targets are not proof that future task mechanics have become harder; the UI no longer promises that unimplemented change.
- A short Web Audio completion tone runs after a positive cleared result, once per quest in that page session. Player → Completion feedback can mute it on the device. Browser audio availability/autoplay still applies.

## Streaming and drafts

`POST /scans/{lane}/route/stream` emits an immediate SSE status followed by a validated, committed route or an error event. The iterator owns its database transaction. The client handles split frames and a closed/error stream without creating an actionable partial route. The existing JSON endpoint remains available.

This is status streaming plus a checked final route, **not token-by-token model rendering**. Strata buffers structured JSON in the tested preset. Raw partial JSON never becomes a playable quest.

For Strata/Qwen, the tested fast configuration uses `AI_REASONING_BUDGET_TOKENS=0` and `AI_DISABLE_THINKING=true`. Zero budget alone is insufficient; the latter sends `chat_template_kwargs.enable_thinking=false`. It is opt-in because other compatible providers may not accept that field. Deployment examples expose both controls; no live environment was edited.

Offline scan copies are scoped to the authenticated player and lane. Legacy shared copies are removed, saves are serialized by revision, failed flushes stop route creation, conflicts require an explicit resolution, and sign-out/deletion clears device copies. A transient lost session does not erase an account-scoped draft. Device copies are still ordinary browser storage, not encrypted storage; no resume file or medical data is cached there.

## Verification and artifacts

See [the run report](../research/ADAPTIVE_SUPPORT_INTEGRATION_RESULTS_2026-11-14.md) for the final counts, raw inputs/outputs and browser evidence. Tests cover real PostgreSQL migration/lifecycle behavior, owner isolation, replay, no support XP, explicit-rating handling, capacity, SSE errors, offline/conflicting saves and first-clear replay protection.

## Release and remaining work

1. Keep Alpha frozen. Review the full branch, which includes earlier uncommitted work. No commit, merge or deployment was made for this pass.
2. Migration `0006` is additive. Its downgrade refuses to discard support audit data or explicit feedback; use a forward fix or a verified backup once used. The earlier unreleased `0005` amendment still needs environment-specific review if an older copy was applied.
3. Keep technical review of generated tasks. Extend checked cards where real users identify missing prerequisites or poorly calibrated tasks. Regex/shape validation cannot prove arbitrary AI instructions correct.
4. Run the [small human feasibility study](../research/ADAPTIVE_SUPPORT_FEASIBILITY_PROTOCOL.md). Synthetic completions are wiring checks, not efficacy evidence.
5. Coins/loot/equipment, mobile connectors, injury/body-map collection, real-user experiment assignment, a learned policy and token streaming remain separate future work. They were not silently implemented or declared complete.
