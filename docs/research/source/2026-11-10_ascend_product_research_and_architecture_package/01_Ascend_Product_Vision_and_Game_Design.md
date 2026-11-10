---
source_file: 01_Ascend_Product_Vision_and_Game_Design.docx
source_package: Ascend Product Research and Architecture Package
source_date: 2026-11-10
source_archive_sha256: 59813E5F6FA5F7BF3A342B509AC2E43FC1A82F754C0B856A35C5271150C72E6B
conversion: imported Word source converted to Markdown; tables preserved as Markdown where applicable
---

ASCEND / PRODUCT BLUEPRINT

# Ascend \| Product Vision & Game Design

An AI-directed real-life RPG where the player grows through real-world accomplishments.

10 November 2026 • Version 1.0 • Concept and design specification

SCOPE NOTE These documents describe the founder’s intended Ascend concept and independently researched market/technology evidence. The live website was accessible, but its interactive application could not be audited from publicly readable content. Features listed as proposed are not claimed to be shipped.

## Executive decision brief

Ascend combines long-term goal coaching, user-created recurring chores, verifiable real-world actions, and a persistent role-playing character representing the user. The AI Director does the complex planning while the user experiences clear missions, meaningful feedback, and an evolving personal story.

CORE PROMISE Your avatar advances when you make real progress. The game is a visible representation of personal growth, not a substitute for it.

## 1. Positioning and non-negotiable principles

The avatar represents the player, not a pet requiring attention or maintenance.

The AI Director is mandatory: it translates goals into quests, detects obstacles, and adjusts plans.

Users can freely add everyday tasks (water the plants, drink water, clean a desk) alongside long-term AI-generated goals.

XP rewards honest engagement; verified mastery, ranks, and major equipment require stronger evidence.

Progression is coherent and specific to real capabilities: coding proficiency does not raise physical strength.

Controls are explicit: users can override tasks, opt out of sensors, choose coaching tone, and disable calls.

Low-friction user experience: keep algorithmic complexity in the background, not in task configuration.

The Director must never claim to have verified something beyond what the evidence supports.

## 2. Target users and jobs to be done

| Segment | Core job | Best initial evidence |
| --- | --- | --- |
| Students and early-career builders | Become capable of shipping real projects | Tests, assessments, Git repositories |
| Fitness beginners | Build consistency and measurable movement skill | On-device pose count, steps, safe milestones |
| Everyday routine builders | Remember and maintain useful chores | Honest check-in, optional camera evidence |
| Multi-goal improvers | Coordinate learning, fitness and personal responsibilities | Balanced goal graphs and scheduling |

Launch recommendation: pick one evidence-rich wedge (coding/technical learning) before expanding into all life areas. Support simple recurring chores from day one, but do not let them dominate the progression economy.

## 3. The dual task system

### 3.1 AI-generated quests

The Director transforms an ambition into a goal graph: outcome → milestones → prerequisite skills → candidate quests. Each quest has a purpose, a time estimate, a difficulty band, a measurement method, and a recovery path.

### 3.2 User-created tasks

Users may add “Water my balcony plants daily”, “Drink a glass of water after breakfast”, “Clean desk every evening”, “Read ten pages”, or a one-time custom task. They can use plain language and let the system infer a recurrence, reminder window and optional evidence mode, then confirm the setup.

| Task class | Examples | Default evidence | Design rationale |
| --- | --- | --- | --- |
| Visible-state chore | Make bed; clear desk | Optional before/after photo | Visible change often assessable |
| Action-oriented chore | Water plants; feed pet | Self-attestation or short clip | A still photo rarely proves the action |
| Private habit | Drink water; personal hygiene | Self-report; optional quantity input | Avoid intrusive verification |
| Sensor-based | Walk; steps | Permissioned Health Connect/HealthKit | Quantitative but not perfect |
| Knowledge/work | Solve problem; code task | Evaluation with tests/rubric | Mastery can be assessed |

### 3.3 Photo-evidence mode

For eligible chores, the app offers “Take proof” using the live camera. The Proof-of-Action subsystem compares this capture to recent consented evidence from the same task, checks near-duplicates, looks for the expected object/state, and labels the result accepted, plausible but unverified, or needs another attempt. A cryptographic SHA-256 hash protects integrity and flags exact byte-for-byte reuse; a perceptual hash and scene model compare visual similarity. Photo evidence never proves hidden actions such as drinking or watering by itself. [T4][T5][T6]

## 4. Character, identity, and organic world design

The avatar starts with a small set of base attributes derived from the user’s chosen objectives, not speculative psychological labels. The character evolves through visible clothing, posture, aura, tools, skill animation and guild rank. Equipment has a backstory tied to real completed milestones: a “Builder’s Blade” is earned by passing an actual engineering boss test.

| Progression variable | What it represents | Earned from |
| --- | --- | --- |
| XP / Level | Effort and mission participation | Completed quests with reasonable daily caps |
| Mastery / Skill points | Estimated actual ability | Tests, repeated performance and evidenced outcomes |
| Rank | Validated milestones | Boss encounter and corroborated artifacts |
| Equipment | Personal history and accomplishments | Specific unlock criteria, not random grind |
| Story arc | Journey through the user’s stated goals | Coherent sequences and meaningful breakthroughs |

### 4.1 A grounded reward economy

Separate participation XP from demonstrated mastery; label “self-reported” and “verified” progress clearly.

Prevent trivial-task farming: diminishing XP for repeated low-value routine tasks while preserving streak credit.

Prefer satisfying narrative milestones and cosmetic unlocks over manipulative random rewards.

Use anti-burnout safeguards: rest, recovery and adjusted goals can count as progress when appropriate.

Do not rank people across unrelated life domains using a single supposedly objective power score.

## 5. Quest taxonomy and narrative loop

| Type | Purpose | Illustrative mission |
| --- | --- | --- |
| Main quest | A meaningful long-term goal | Ship a working portfolio app |
| Daily quest | A doable next step | Write a parser and pass four tests |
| Side quest | User-owned maintenance or exploration | Water plants after breakfast |
| Training quest | Build a prerequisite | Practice conditionals with feedback |
| Boss encounter | Demonstrate integrated mastery | Complete project against hidden rubric |
| Recovery quest | Reconnect after a block | Make a 10-minute version of missed task |
| Rest / maintenance | Sustain safe progress | Schedule a recovery day |

## 6. AI Director experience and intervention

After repeated missed missions, the Director should notice a pattern but not assume motivation or mental state. It asks permission to check in, offers targeted questions, listens to the user’s account, proposes a changed strategy, and records the chosen adjustment. Voice calls must be opt-in, with explicit hours, maximum frequency, and ability to turn them off instantly.

| Observed pattern | Questions to ask | Possible intervention |
| --- | --- | --- |
| Repeated test failure | Which concept or step is confusing? | Prerequisite quest; worked example; lower difficulty |
| Task skipped despite ability | Does the time or environment still work? | Reschedule, reduce size, split into two |
| Routine task forgotten | Would a trigger-based reminder help? | Context cue, calendar slot, simpler check-in |
| Multiple goals stalled | Are the goals still your priorities? | Pause low-value arcs; concentrate on one |
| Evidence mismatch | Was the camera blocked or task not visually provable? | Accept self-report, alternative evidence, retry |

## 7. Example end-to-end user journeys

### Journey A: coding career goal

1. User says “I want to become capable of building AI applications.”

2. Director asks what the user already knows and offers a short baseline assessment.

3. A milestone graph produces a first quest: implement a small API endpoint.

4. Code runs in a sandbox; tests grade functionality and independent problem solving.

5. XP is awarded for work; mastery updates only when assessment evidence warrants it.

6. If the quest fails repeatedly, Director asks what blocks the user and replans.

7. A validated finished application unlocks a rank and story equipment.

### Journey B: everyday plant watering

1. User adds “Water the plants on the balcony each morning.”

2. System proposes daily recurrence, reminder window, and optional evidence (“quick check-in” by default).

3. For photo mode it records an opt-in baseline of the plant/pot and scene fingerprint.

4. At completion, it compares live capture with the last several photos, screening exact/near duplicates.

5. A still plant photo may confirm the same plant is present but does not establish watering; it is labeled limited evidence.

6. Optional short clip showing water application can strengthen confidence, otherwise use honest self-report.

7. Director adapts reminders or task timing if the user reports difficulty.

### Journey C: daily hydration

1. User adds “Drink water after waking up.”

2. Ascend offers a low-friction quick log rather than compulsory camera surveillance.

3. If requested, a photo may identify a glass but cannot prove consumption.

4. The app rewards the consistent check-in without representing it as clinically verified intake.

5. Director can adjust the cue or schedule, while avoiding medical hydration recommendations unless appropriately qualified.

## 8. Interaction requirements and tone

Onboarding should deliver a first meaningful quest before premium gating.

The quest card should say why this action matters, approximate effort, evidence option and reward.

Quest completion must have a predictable fallback when camera/sensors fail.

Every Director recommendation should be explainable in one sentence, with a “Change plan” control.

Failure language must be respectful: never shame, threaten or punish basic needs.

Difficult missions should feel like an invitation to advance, not an arbitrary penalty.

## 9. Success metrics and experiments

| Metric | Definition | Why |
| --- | --- | --- |
| D1 / D7 / D30 retention | % of cohorts returning on each day | Habit-forming utility |
| Verified milestone rate | % reaching a valid milestone within 28 days | Real-world efficacy |
| Honest completion rate | Completed tasks with evidence confidence attached | Anti-inflation |
| Recovery success | % resuming meaningful activity 7 days after intervention | Director value |
| False rejection rate | Valid photos rejected by proof layer | Trust and friction |
| Self-report fallback rate | % using lower-friction evidence alternatives | Accessibility |
| Cost per engaged active user | AI, vision, storage and messaging costs | Unit economics |

Run a controlled test comparing user-created static tasks, AI-generated tasks and adaptive Director plans. Track the same outcome metrics for each cohort; otherwise improved engagement may be mistaken for improved capability.

## 10. Prioritized release plan

| Phase | Deliverables | Exit gate |
| --- | --- | --- |
| P0 - Minimum closed loop | Goals, skill graph, custom recurring tasks, Director, coding checks, avatar, self-report | Users complete first meaningful goal step |
| P1 - Evidence and recovery | Photo proof pilot, repeated-failure intervention, voice in-app, calibrated XP | Proof rejection and recovery metrics within guardrails |
| P2 - Physical domain | Pose-based exercise checks, step integrations, safe milestone rules | Device and fairness validation |
| P3 - Deeper world | Multi-domain equipment, party/guild elements, contextual story | Improves outcome and retention in experiments |

## 11. Risks and design responses

A photo is not synonymous with truth; every validator must state exactly what it can observe.

Privacy risk grows with intimate daily images; use on-device processing, short retention and opt-in data controls.

Game mechanics can create burnout or meaningless grinding; reward mastery, autonomy and rest.

AI planning can make confident but poor recommendations; retain user control and guardrails.

Gamification effects can be modest; experimental evidence shows slight average increases in activity, not guaranteed transformation. [R14]

## Sources and traceability

Sources are included for reproducibility. Product features are based on public descriptions and may change; store thresholds are cumulative downloads, not active users. Claims and estimates are labeled as such.

[T4] NIST, SHA-256 glossary https://csrc.nist.gov/glossary/term/SHA_256

[T5] OpenCV, image hashing algorithms https://docs.opencv.org/4.12.0/d4/d93/group__img__hash.html

[T6] Analysis of perceptual hashing algorithms (2021) https://www.sciencedirect.com/science/article/pii/S1877050921011030

[R14] Systematic review of gamified physical activity apps (2024) https://pmc.ncbi.nlm.nih.gov/articles/PMC11701442/
