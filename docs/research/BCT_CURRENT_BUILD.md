# Behavior change techniques in the current Ascend build

**ID:** `RESEARCH-BCT-20261114` · **As of:** 2026-11-14  
Adapted from the [14-page supplied guide](source/2026-11-14_behavior_design_guides/01_BCT_Taxonomy_93_Techniques_Ascend_Study_Guide.md). Delivery is governed by the [unified plan](BEHAVIOR_DESIGN_UNIFIED.md).

## What we adopt

The taxonomy provides 93 named ingredients in 16 families for describing interventions. It does not establish which intervention works for an individual, nor authorize all 93 techniques in a consumer coach. The [original paper/repository](https://openaccess.city.ac.uk/id/eprint/3293/) establishes its reporting purpose; the [formal taxonomy](https://www.bct-taxonomy.com/pdf/BCTTv1_PDF_version.pdf) governs coding definitions. Labels below are proposed product coding, not an independently certified BCT audit.

The useful engineering sequence is: player-selected behavior → observed or explicitly reported barrier → eligible support → actual delivered content → outcome with provenance. Missing logs do not prove low motivation. The existing JITAI layer already handles some availability/budget constraints; a technique code cannot bypass it.

## Current feature map

| Candidate | Current Ascend content | Coding boundary |
| --- | --- | --- |
| 1.1 / 1.3 | Player-selected concrete quests / longer-term goal | Behavior and outcome goals are distinct; route selection alone is setup |
| 1.4 | Optional saved cue plus first action, added by this plan | Only an explicitly saved detailed plan; viewing a suggestion is not acceptance |
| 1.2 | Some blocker handling suggests a response | Logging a blocker alone is not full problem solving; do not label every help tap |
| 2.2 / 2.3 | Receipt/history and the player's record of actual work | Self-report remains self-report; XP is not skill measurement |
| 4.1 | Quest instructions and usable checklist support | Candidate code on delivered instructions, not an empty/withheld support response |
| 6.1 | Checked worked examples for selected tasks | Copying instructions again is not necessarily a demonstration; do not auto-code every `guided_example` |
| 7.1 | Possible future reminders | No reminder scheduler is enabled by the start plan; a stored cue is not an observed prompt |
| 8.7 | Future graded, achievable progression | Reducing scope once or reviewing the same work does not establish a graded sequence |
| 15.2 | Optional mental rehearsal prompt | Timestamp records the user's report of picturing the start; no verification or XP |

The initial machine-readable support trace deliberately uses a narrow candidate classification (4.1 for delivered instructions). Richer classifications need a content audit. That is more useful than asserting eight techniques because a UI button was called “help.”

## All 16 families: adoption boundary

| Family | Treatment in this build |
| --- | --- |
| 1 Goals and planning | Existing goals/quests plus optional Career cue plan; no binding behavioral contracts |
| 2 Feedback and monitoring | Existing self-report, explicit ratings and receipts; no inferred monitoring/biofeedback |
| 3 Social support | Relationship quest may ask the player to contact someone themselves; no contact access/social delivery |
| 4 Shaping knowledge | Instructions and checked examples; no claim every explanation is an experiment |
| 5 Natural consequences | Avoid unsupported outcome promises and fear appeals; clinical claims require review |
| 6 Comparison of behavior | Task examples exist; public ranking and peer pressure absent |
| 7 Associations | Optional cue plan only; no exposure therapy, covert conditioning or automatic calls |
| 8 Repetition and substitution | Current support can change presentation/scope; habit formation/graded progression require longitudinal evidence |
| 9 Comparison of outcomes | Future transparent choices; no fabricated expert endorsement |
| 10 Reward and threat | Existing deterministic XP; no threats, money stakes or claims that points prove mastery |
| 11 Regulation | Lower setup burden; pharmacology/paradoxical treatment instructions out of scope |
| 12 Antecedents | Future voluntary environment setup; no device control, surveillance or body-change intervention |
| 13 Identity | Optional character framing; stats describe app evidence rather than human worth |
| 14 Scheduled consequences | No punishment/removal of earned progress; do not relabel current completion receipts as backward chaining |
| 15 Self-belief | Truthful feedback and optional picturing of an action; no forced positivity |
| 16 Covert learning | No imagined punishment; no autonomous clinical imagery techniques |

All 93 source entries remain navigable in the retained extraction. The smaller product catalogue is intentional, not a claim that 93 features are implemented.

The [complete adoption matrix](BCT_93_ADOPTION_MATRIX.md) assigns a current-build treatment to every source label.

## Corrections to the supplied guide's interpretations

- **14.1:** its example describes tracking ordinary effort cost. The formal technique instead involves contingent loss of something valued. Ascend will not implement that punitive mechanism under a harmless-sounding label.
- **14.5:** ordinary completion XP is not sufficient. The formal technique concerns building a behavioral sequence backwards with rewards. Current XP stays an internal reward mechanic, not proof of this technique.
- **8.7:** a smaller next step is a useful product heuristic; a progressive graded-task sequence is a stronger claim requiring actual progression and review.
- **8.2:** a written checklist for the same quest changes presentation; it does not necessarily substitute a different behavior.
- **1.2:** naming a barrier without examining it and selecting a coping response is incomplete coding.
- A technique appearing in the guide is neither clinical clearance nor permission to collect sensitive information. This import changes no health/calling/telemetry consent.

These corrections follow the official definitions, rather than treating the guide's original Ascend illustrations as equivalent to those definitions. No efficacy percentage or dopamine claim is justified by this catalogue.

## Evaluation

Use the existing support occurrence log to ask what content was actually delivered, for which owned task, under which budget/provenance, and what later outcome was recorded. A descriptive code can help audit that sequence; it cannot prove the intervention caused the outcome. Prospective assignment and human measures are specified in the unified plan, not enabled automatically.
