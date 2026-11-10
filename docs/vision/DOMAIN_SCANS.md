# Career and Workout scans

**Vision ID:** `VISION-DOMAIN-SCANS`
**Status:** draft; documentation only; 2026-11-10
**Scope:** Career and Workout setup after the player has entered the product. Relationships is deliberately deferred.

## Product decision

Each core lane should eventually have a concise, purposeful setup experience. It is not a questionnaire for its own sake. A scan answers only what the planner needs to propose one credible next action and lets the player skip or complete it later. The preferred interaction is **tap, confirm, continue**: selectable visual cards and illustrated canvases first, with optional text only where it adds real personal context.

Career gets a **Career Scan**. Workout gets a **Workout and Recovery Scan**. “Body scan” may be used informally in product conversation, but the app must not imply that it has performed a physical or medical assessment unless it actually has a validated, consented capability to do so.

The scan is resumable, takes no more than two short steps per lane, and never blocks manual quest creation. The player can choose “not now” and receive a safe generic starter mission.

## Common scan rules

- Ask only information that changes a near-term mission, safety constraint or planning recommendation.
- Reuse already-confirmed facts with their source shown. Never ask the same question twice because the page reloaded or the model forgot.
- Every import, link, parse or AI summary is optional, visible to the player, correctable and removable.
- The AI Director receives a structured, consented summary; it does not become the system of record and cannot modify the player profile, rewards, lane state or health constraints directly.
- A scan produces candidate quests and loadout choices. The player approves the path before it affects the active plan.
- If input affects more than one lane, show the connection and ask for confirmation. No silent cross-lane inference.
- Use the durable draft and provenance rules in [DOMAIN_SCAN_CONTRACT.md](../data/DOMAIN_SCAN_CONTRACT.md).

## Career Scan

### Player promise

“Show us where you are and where you want to go. We’ll turn it into a small career route you can edit. Sharing a resume or public link is optional.”

### Step 1 — What you already have

The player chooses one or more low-friction sources. This is an optional enrichment panel, not a gate before choosing a route:

| Input | What we need | What we do not need |
|---|---|---|
| Brief self-summary | A few sentences about work, study, projects or strengths. | A full biography. |
| Resume/CV upload | Player-selected document and explicit processing consent. | Permanent raw-document storage by default. |
| Portfolio, channel, Git repository or personal-site link | A user-supplied URL and what they want considered. | Broad crawling, connected-account access or background refresh. |
| LinkedIn | Start with a pasted public URL or user-exported content. | Scraping, password collection, automatic profile refresh or message/contact access. |

The scan presents an editable **Career Snapshot**: skills/evidence observed, seniority or learning context chosen by the player, and uncertainty/missing information. The player can remove any item before continuing.

### Career route map

The main Career Scan surface is a visual route map, not a blank prompt. The player taps one primary path and may tap a second “also exploring” path:

| Cluster | Initial visible paths |
|---|---|
| Build software | Frontend, Backend, Full stack, Mobile, Cloud/DevOps, QA/Automation, Cybersecurity |
| Data and AI | Data analytics, Data science, Machine learning, AI engineering, LLM applications, MLOps |
| Create and lead | Product, UI/UX design, Growth/marketing, Sales, Operations, Founder/independent |
| Universal outcomes | Portfolio/project, Interview readiness, Career switch, Promotion/leadership, Certification, Job search |

Selecting a path opens only 4–6 relevant skill chips, each with a short plain-language label. Backend may show `Python`, `APIs`, `Databases`, `Testing`, `System design`, and `Cloud deployment`; LLM applications may show `Python`, `Prompt/evaluation`, `RAG`, `Tool use`, `Safety`, and `Deployment`. Chips are suggestions, not skill claims. The player can tap **Already use**, **Want to build**, or **Not now**.

**Interview readiness** is always available as a first-class outcome, regardless of the selected path. It can produce a route for role research, story bank, portfolio proof, mock interview practice and role-specific fundamentals without pretending the player is ready for a job.

### Step 2 — What route do you want to build

Ask only these planning questions. A small free-text “What else matters?” field supports personal tools, constraints, skills or context such as `Python`, but it is never required:

1. **Direction:** role, craft, project or skill to sharpen.
2. **Destination:** a concrete next proof (for example, portfolio project, interview readiness, credential, job search, stronger work habit).
3. **Current edge:** choose a self-assessed starting point or “not sure.”
4. **Available rhythm:** reuse the capacity already set; offer an inline edit rather than a second time questionnaire.

The result is one editable route: `current evidence → next capability → first proof → first 5–30 minute mission`.

### Career and Money connection

Career context may make a Money goal relevant, such as an income-stability, job-search budget or salary-negotiation learning goal. It must be presented as a **candidate connection**, never inferred as a financial fact:

> “This route may also support Money through income stability. Add a Money goal?”

Only an explicit player confirmation creates a Money-lane draft. The Director must not infer income, debt, salary, spending, employability, financial risk or creditworthiness from a resume, LinkedIn profile or career goal.

### Career loadout

The player may choose a **Career Armor** theme that represents the route they are building: Builder, Analyst, Creator, Communicator, or a player-named option. It is narrative identity and presentation only. It can unlock an appropriate quest template or route-card layout, but it cannot change actual career skill, grant XP, rank the player or promise employment outcomes.

## Workout and Recovery Scan

### Safety boundary

This is a player-provided readiness and training-preference profile, not a medical assessment, diagnosis, injury treatment, or exercise clearance. The app does not decide whether someone is medically safe to train. It does not collect an unbounded medical history, provide rehabilitation plans, or let an AI reassure a player that training is safe.

ACSM screening materials distinguish when medical clearance may be appropriate and recommend gradual progression for applicable inactive/asymptomatic people; PAR-Q+ is a structured screening tool, not a model prompt. Any future implementation requires clinical, legal and privacy review before reproducing or adapting a validated questionnaire. [ACSM screening guidance](https://www.exerciseismedicine.org/assets/page_documents/ACSM%20Preparticipation%20Screening%20Guidelines.pdf), [APTA PAR-Q+ reference](https://www.apta.org/patient-care/evidence-based-practice-resources/test-measures/physical-activity-readiness-questionnaire-par-q-par-q).

### Step 1 — Tap-based readiness and constraints

Show this as an optional illustrated body canvas before recommending a workout path. It must be fast enough to skip in one tap and must not resemble a medical diagnosis tool.

The canvas has broad, tap-safe zones: `neck/upper back`, `shoulder`, `elbow/wrist/hand`, `lower back`, `hip`, `knee`, `ankle/foot`, and `other/not listed`. Tapping a zone opens only: `old injury — train around it`, `current discomfort — keep it gentle`, `movement I avoid`, `following a clinician/coach plan`, or `not an issue`.

The selection creates a non-diagnostic movement constraint. It does not collect an injury name, severity, medical history or treatment plan by default. Do **not** put individual organs, diagnoses or pathology labels on the body map. A kidney stone, disc bulge, medication or similar condition cannot be safely reduced to a visual hotspot. Offer a separate optional **Health consideration** card: `I have clinician guidance`, `I want to pause workout suggestions`, `I prefer to keep this private`, or `Not now`.

In a collapsed optional **Health habits** card, the player may choose a Health goal such as `track/reduce tobacco`, `track/reduce alcohol`, `track/reduce another substance`, `sleep`, `stress`, or `other`. This creates a private Health-lane candidate only after confirmation. It must not provide detox, withdrawal, addiction treatment, medical advice or pressure to disclose.

Show this as optional, plain-language, just-in-time information before recommending a workout path:

- “Do you have a current injury, condition, or clinician guidance that should change your movement plan?” — `yes`, `no`, `prefer not to say`.
- If `yes`, offer a limited player-controlled choice: **movements to avoid**, **intensity limit**, **only follow an existing clinician/coach plan**, or **pause workout recommendations**. A short private note may be optional; it is sensitive data and is not sent to the AI Director by default.
- If the player reports a potential urgent symptom, clinician restriction or uncertainty requiring clearance, stop automated workout-path recommendations and show a non-diagnostic prompt to seek appropriate local clinical guidance. Do not show a “safe to train” verdict.
- Let the player proceed with a non-exercise or recovery-support option only if it does not contradict the stated constraint.

The first release should avoid reproducing a medical questionnaire verbatim. It must use clinically reviewed language and a tested escalation policy before asking symptom-specific questions.

### Step 2 — What do you want to build

Begin with an illustrated **sport and movement picker**. The player taps at most three interests: Football/Soccer, Cricket, Pickleball, Swimming, Badminton, Running, Cycling, Strength training, Mobility, Martial arts, Team sport, or “Something else.” A sport is an interest, not a capability claim. The visual can use a character carrying sport-specific equipment or moving in sport-specific poses; every hotspot must have a text label, selection state, simple tap target and chip/list equivalent.

Then ask for a compact training route:

1. **Goal:** strength, muscle, endurance, mobility, sport skill, return-to-routine, or player-defined.
2. **Starting point:** complete beginner, returning, consistent, or “not sure.”
3. **Environment:** home, gym, outdoors, class/coach, equipment available, or no equipment.
4. **Rhythm:** reuse capacity; ask only which days/windows feel realistic.
5. **Preference:** choose an enjoyable activity or say “help me explore.”

The result is an editable route: `constraint-aware starting option → simple session → recovery check-in → next progression`. It must always include a lower-effort alternative and a rest/defer route.

### Workout, Health and recovery connection

Workout and Health are separate product lanes: training is not recovery, and recovery is not evidence of training. A player-approved Workout constraint or schedule can inform a **Health planning prompt** such as “protect recovery time,” but does not create a health diagnosis or automatically copy sensitive details into Health.

The player chooses one of:

- “Use this for Workout only.”
- “Also use this to plan recovery in Health.”
- “Keep this private; do not use it for planning.”

### Workout loadout

The player may select a **Training Weapon** theme—such as Foundation, Barbell, Runner, Mobility, Racket, or a player-named option. It represents the training route, not physical ability. It may unlock a matching session template, visual identity or routine slot, but cannot boost workout XP, override a health constraint, claim injury prevention or substitute for coaching.

## Relationships

Relationships remain a slow, separate discovery area. Do not add a relationship scan, contact import, message analysis, score, prompt or notification workflow to this plan. Manual, player-authored relationship quests remain the only permitted future direction until a separate vision, consent and threat-model record is approved.

## First missions after a scan

| Lane | First safe candidate | Completion truth |
|---|---|---|
| Career | Save an editable route and do one 5–20 minute capability task chosen by the player. | Route setup unlocks planning context; only the real capability task is eligible for core XP. |
| Workout | Choose an approved beginner/returning movement option or recovery-safe alternative and perform the smallest valid session. | Only record what the player reports or approved evidence supports; never claim clinical validation. |

## Acceptance criteria for a later build

- Each scan is usable in two short steps, saved as a draft and skippable without punishment.
- Resuming shows saved choices and source provenance; it never demands re-entry after network/reload failure.
- Career imports are consented, reviewable and removable; LinkedIn access follows official terms rather than scraping.
- Health/injury input is isolated as sensitive data, excluded from model prompts by default and never used for diagnosis or clearance; a body canvas stores broad movement constraints, not diagnoses.
- AI output is a structured candidate route with confidence/unknowns; the player approves any active quest or cross-lane draft.
- Cosmetic armor/weapon choices are transparently non-power-bearing.
- Career path, skill and outcome cards work through taps, keyboard and a labelled text/list alternative; sports/body images have the same equivalent controls.
