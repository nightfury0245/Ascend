# Strata and engagement-loop evaluation

**Date:** 2026-11-14, Asia/Kolkata  
**Record ID:** `EVAL-STRATA-20261114`
**Scope:** synthetic local evaluation and source review; no production player writes, deployments or reward changes.  
**Status:** completed locally: 129 real model requests, 130 deterministic probes. No application changes promoted.

## What is being measured

This evaluates response latency, accepted AI output versus fallback, task constraints, useful completion criteria, visible progression and continuity to a next action. It does not measure dopamine, addiction, retention, or actual user satisfaction. Those require different evidence; no real-player session dataset was used in this run.

The model is the installed `qwen3.8-flash-next-iq3_s` preset, on the desktop's RTX 3060 (12 GiB VRAM) and approximately 64 GiB system RAM. Strata is bound to localhost. Its engine reports 131072 context tokens. Initial model loading is separate from request timings.

## Protocol and artifacts

- `backend/tools/evaluate_strata.py`: sends real requests through the application's current gateway and validator, using a recording in-memory object instead of a database. Every request body, raw response including returned reasoning, application-served output, timing, token usage and failure status is saved. Authorization headers are excluded.
- Career matrix: four outcomes × eight profiles (minimal, Python beginner, senior backend, five-minute limit, no CV/phone-only, offline SQL, designer, and prompt injection).
- Paired baseline and experimental Director v2 prompts use the same model, token limits, temperature and inputs. Only the system prompt changes. V2 is an experiment, not deployed application behavior.
- Goal proposals: eight synthetic goals spanning the core lanes and a malicious input.
- Stream probes measure first parsed SSE data event, first hidden-reasoning event and first visible content separately; heartbeat/comment bytes are excluded.
- `backend/tools/evaluate_loop.py`: runs 96 Workout combinations, nine reward-policy previews, six skill-progression steps, five validator boundary probes, six Career capacity cases and eight goal-routing cases with full inputs and outputs.
- `backend/tools/review_strata.py`: adds source fingerprints and explicit rejection diagnostics to the readable report.

The first batch is saved at `output/strata-evaluation/2026-11-14_batch01/index.html`; each case also has standalone JSON. Deterministic probes are in `loop-probes.json`. Sequential requests avoid concurrent contention, but alternating system prompts changes prefix-cache behavior. This is not a production multi-user load test.

## Measured Strata results

| Experiment | Career calls | AI accepted / fallback | Median | p95 |
| --- | ---: | --- | ---: | ---: |
| Current prompt, 384-token reasoning budget | 32 | 32 / 0 | 16.889 s | 20.186 s |
| Longer Director v2, same reasoning budget | 32 | 29 / 3 | 18.898 s | 22.113 s |
| Current prompt, thinking explicitly disabled, matched learning-skill subset | 8 | 8 / 0 | 9.872 s | 10.032 s |
| Compact one-quest v3, thinking disabled, same subset | 8 | 8 / 0 | 8.181 s | 9.179 s |
| Compact one-quest v3, thinking disabled, full matrix | 32 | 32 / 0 | 8.322 s | 10.142 s |
| Current prompt, thinking disabled, three identical warm-repeat inputs | 3 | 3 / 0 | 5.193 s | 10.157 s |

There were also eight goal calls (seven AI-accepted, one fallback) and six stream calls. Total: **129 real requests**. The deterministic probes add **130 recorded cases**. The backend unit suite passed **119 tests** after adding the evaluation harness tests; the PostgreSQL integration suite was not rerun for this evaluation-only pass.

The matched eight-profile baseline with reasoning enabled had a median of 17.16 seconds; disabling thinking reduced it to 9.872 seconds. Adding the compact one-quest prompt reduced it further to 8.181 seconds on that subset. These are local measurements with synthetic profiles, not a guarantee for other hardware or concurrency.

All three v2 Career failures came from an optional second quest with `minutes=2`. The first quest was usable, but the application rejected the whole route and served its fallback. One such fallback required an existing CV from a phone-only user who explicitly had none. This motivates constrained repair or dropping an invalid optional quest, not inventing extra work to pad its duration.

Two baseline portfolio cases substituted CV editing for portfolio work. The compact prompt is faster, but it is **not approved as a production fix**: the fast designer example had a verified wrong shortcut, and some minimal-profile outputs remained generic. The same designer request had byte-identical request bodies in two runs but returned different text despite temperature zero. Application traceability therefore needs stored proposal versions and evidence, not an assumption that model calls are repeatable.

The four structured stream probes first delivered visible content at 15.75–17.47 seconds, at completion, with three parsed data events each. Two unbuffered/no-thinking probes began visible raw JSON content at 3.827 and 5.777 seconds and completed at 9.153 and 9.181 seconds; both completed routes passed the domain validator. This demonstrates provider-level streaming behavior. A JSON fragment is not a validated quest, and the app still needs a safe presentation/validation path before this becomes user-facing streaming.

Warm identical inputs took 10.157, 5.193 and 4.822 seconds; the latter two reused 481 prompt tokens. They are a best-case cache check, not the expected latency for new users.

All inputs, outputs and settings: [main batch](../../output/strata-evaluation/2026-11-14_batch01/index.html), [matched fast experiment](../../output/strata-evaluation/2026-11-14_fast01/index.html), [full v3 matrix](../../output/strata-evaluation/2026-11-14_v3_full/index.html), [warm repeats](../../output/strata-evaluation/2026-11-14_warm01/index.html).

## Confirmed findings from deterministic probes and source review

| Finding | Evidence | Practical implication |
| --- | --- | --- |
| Focus mode hides the actual action instructions. | `QuestFlow.Focus` renders title/timer/`expected_outcome`, but never description or completion criteria. `scans.accept` saves description and criteria but not expected outcome; Act I starts via `flow.focus`, bypassing the detailed Brief. | A useful AI answer can turn into a timer with no instructions at the exact moment the player starts working. This is a source-proven delivery break, independent of model quality. |
| “I'm stuck” does not ask the Director for help. | Focus displays the static `STUCK_TIPS` list. There is no contextual AI request in that interaction. | The model helps plan a task but does not currently help a player execute it. A larger planning prompt cannot supply a missing interaction. |
| Structured streaming is buffered by Strata. | Four real `stream=true` probes with `response_format=json_object` emitted three parsed data events at the end; first visible content arrived at 15.75–17.47 seconds, alongside the full response. `serve/server.py:structured_chunks` buffers and validates structured streams; the server advertises `stream_buffered=true`. | Enabling streaming in the application alone will not produce token-by-token visible feedback on this path. |
| A fallback can change the goal's lane. | A screen-free wind-down goal produced a model typo, `health/mental_wwellbeing`. The gateway rejected it, and keyword fallback assigned Money/financial discipline because no known keyword matched. Raw request and both outputs are saved as goal-5. | A malformed skill key must not turn a recovery goal into a financial task. Fallback semantics need their own tests. |
| Workout route ignores the available-minute argument. | All 96 combinations with a ten-minute capacity yielded a 20- or 35-minute first session; `build_route` passes capacity to Career only. | A user can be assigned more work than they said they could do. |
| Career fallback can also exceed a small capacity. | Capacity probes at 0, 3 and 5 minutes still produce a ten-minute interview task because `career_route` floors its budget at ten. | A fallback must obey the same constraints as the AI proposal. The initial 32-profile model matrix separately tests a five-minute limit stated in the note. |
| The main radar is a long-term mastery score. | One cleared difficulty-one Career quest on one of ten catalogue skills yields 2/100. Two clearances yield 3/100; more difficulty-one clearances remain at 3 in the probe. | The app needs immediate artifact/quest feedback beside the honest mastery score. Do not inflate mastery to make the chart move. |
| Some adaptation messages do not apply the change they announce. | `feedback.adaptations` emits `vary_format` and `add_review`; `quests._adapt` persists difficulty and capacity changes but only logs those other keys. | A bored/stuck player can be told the app adapted while receiving the same format again. Estimate ratios do affect scheduling; that working path should not be confused with the missing format change. |
| Shape validation is weaker than task-quality validation. | Empty criteria, vague criteria, missing action descriptions and a setup task disguised under “Complete your Career checkpoint” pass the tested validator. A direct “Name your next skill” title is rejected. | Valid JSON is insufficient evidence of a useful quest. |
| Concrete instructions can still be technically wrong. | The fast v3 designer case directs the user to create a Figma component with `Ctrl+Alt+C`. Figma's official component instructions specify `Ctrl+Alt+K`. See `2026-11-14_fast01/014-director_v3-learn_skill-designer.json` and [Figma's component guide](https://help.figma.com/hc/en-us/articles/360038663154-Create-components-to-reuse-in-designs). | A schema-valid, fast response can still frustrate a person trying to follow it. Use checked task mechanics and tool-specific verification. |
| Reward continuity ends at the receipt in common paths. | `QuestFlow.afterReward` closes the overlay after relevant cinematics; it does not offer a contextual next quest. | Returning to the dashboard asks the player to find momentum again. |
| Immediate completion feedback is incomplete. | No coin/loot/inventory/equipment or completion-audio implementation was found in application source. | XP is carrying most of the feedback experience on its own. More currencies without utility would not address the underlying task quality. |
| Current short debriefs default to neutral engagement. | Quick details are collapsed; `engagement` starts at 3 and is still submitted. | A default value must not be interpreted as an observed user rating or proof that quests feel right. |
| First-clear reward is gated by reported minutes as well as completion. | The policy preview distinguishes a two-minute clear from a five-minute clear of the same ten-minute quest. | Review how this interacts with a task whose actual useful output takes less time than estimated. The preview is arithmetic, not another database transaction test. |

## Research informing the next experiment

Woolley and Fishbach studied reward timing and intrinsic motivation across experiments. Their results motivate testing an immediate, understandable connection between the action and its benefit, rather than only increasing reward size. They do not establish that a sound, XP animation, or any particular latency target will improve Ascend. [Original study](https://marketing.wharton.upenn.edu/wp-content/uploads/2019/04/04.11.2019-Fishbach-Ayelet-PAPER-Its-About-Time.pdf)

Kivetz, Urminsky and Zheng observed effort changes as participants approached rewards in loyalty-program settings. For Ascend, the testable inference is to make the distance to an honest near-term milestone legible. This is not a reason to fabricate skill evidence or copy purchasing incentives into health/work tasks. [Original study](https://home.uchicago.edu/ourminsky/Goal-Gradient_Illusionary_Goal_Progress.pdf)

## Candidate implementation priorities after the batch

1. Keep the instructions and observable completion checks on the working screen. Supply a task-specific assist/work surface instead of only a timer and generic stuck tips. Ground task mechanics in a versioned catalogue of checked exercises, examples and completion checks.
2. Enforce a real time/effort ceiling and prerequisites in the deterministic planner/validator. A tired five-minute user must get an achievable unit with an observable result.
3. Test a compact, one-quest Director and lower reasoning budget against the exact baseline. Promote only if acceptance and human-reviewed usefulness hold up; changing the prompt alone may worsen rejection rates.
4. Show the completed artifact and the specific ability practised immediately. Keep mastery honest and use explicit short-term progress for the first few wins.
5. Apply format/prerequisite adaptations rather than just announcing them.
6. Put one contextual next action in the receipt, with an equally clear finish-for-today choice.
7. Distinguish default feedback from explicit feedback, then roll up time-to-first-action, quest completion, perceived effort and receipt-to-next-action. Avoid turning this into another questionnaire.

These are hypotheses and implementation candidates. A successful model benchmark is not evidence of a successful user loop. A short usability session followed by voluntary next-day return is still needed.
