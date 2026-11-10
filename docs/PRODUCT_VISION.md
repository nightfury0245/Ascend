# Couch Life — Product Vision and Game Loop

## Product promise

Couch Life is a private life RPG that turns small, real-world actions into visible progress. It is not a slot machine, a social feed, a medical product, or an automated financial adviser.

The player should leave a session with one clear next action, feel an honest sense of completion when it is done, and be able to see why their progress changed.

## Fixed core lanes

The future product has five first-class lanes:

| Lane | What it represents | Examples of evidence |
|---|---|---|
| Money | Day-to-day financial stability and intentional spending | manual check-in, consented transaction category summary |
| Career | Work capability, job search, craft and professional momentum | portfolio action, learning output, focused work block |
| Relationships | Deliberate care for chosen people | user-recorded check-in or planned contact |
| Workout | Training and physical activity | completed session, Health Connect activity summary, optional on-device workout session |
| Health | Recovery, energy and sustainable routines | sleep/recovery check-in, meal or mobility routine, Health Connect summary |

These are product lanes, not diagnoses or measures of human worth. Workout and Health are separate because training load and recovery can move in different directions.

Everything outside these lanes is a **user-defined lane**. A user may create `Creativity`, `Parenting`, `Study`, `Faith`, or another personally meaningful lane, with their own name, icon, goal and evidence rules. It must not silently become a global attribute or affect other users' scoring.

### Current-state note

The existing application still has a broader six-attribute catalogue. This document is the target product model, not permission to silently migrate player data. A five-lane migration needs its own design, migration, API compatibility review and tests.

## The completion loop

The core loop is deliberately short and truthful:

```text
Choose one quest → do a real action → record outcome → receive a clear receipt
     → see lane progress → optionally spend earned coins on a loadout choice
     → receive the next small, reachable quest
```

### Quest contract

Every quest must state:

- its lane and the real-world outcome it serves;
- an estimated effort band: 5, 15, 30 or 60 minutes;
- the smallest valid completion condition;
- an honest alternative outcome: completed, partial, rescheduled, skipped, or recovery;
- why it was offered and which deterministic rule or approved plan produced it.

The planner should normally surface one primary quest and at most two alternatives. A recovery day must never look like failure.

### Completion receipt

Finishing a quest should feel satisfying in under two seconds without obscuring what happened:

1. The player confirms `completed`, `partial`, or another honest outcome.
2. The UI immediately shows the concrete action recorded.
3. A short, optional sound/haptic/animation acknowledges it; reduced motion and sound-off are first-class settings.
4. A receipt shows XP, coins, lane progress and any item unlock with the exact reason.
5. The next screen returns to a calm “what matters now?” state—not an endless reward feed.

The “ding” is confirmation, not manipulation. Never require sound, flashing effects, or rapid interactions to progress.

## Progression and rewards

### Three separate systems

| System | Meaning | Deterministic rule |
|---|---|---|
| XP | Long-term, verified growth from effort and evidence | awarded once per qualified quest/evidence event; no time-only farming |
| Coins | Small, spendable acknowledgement of completed or honestly closed loops | fixed per quest band and outcome; shown in a receipt and ledger |
| Loadout | Fictional gear, cosmetics and planning affordances | unlocked from transparent milestones or a published coin price |

XP is never purchasable. Coins are not a cash currency, have no withdrawal value, and are not tied to ads, gambling, streak insurance, or paid loot boxes.

### Equipment rule

Equipment may make the RPG layer feel richer, but it cannot fabricate real progress.

- **Real lane progress** comes only from valid quest and evidence events.
- **Loadout power** is displayed separately from real lane progress.
- Gear can unlock presentation, a themed quest template, a saved routine slot, or a planning convenience.
- Gear must not multiply XP, suppress recovery, hide a missed task, or make a player “stronger” in a way that misrepresents verified behavior.
- Every item has an acquisition source, date and effect shown in the inventory ledger.

Start with deterministic milestone unlocks and a small published shop. Do not ship random loot until a separate experiment demonstrates that it improves return-to-action without increasing regret, compulsive use, or support burden. If randomness is ever introduced, disclose the odds, never sell chances, and provide a non-random route to every functional item.

### Reward policy

- Reward completion, truthful partial completion, thoughtful rescheduling, and recovery when appropriate.
- Do not punish a missed day with lost XP, broken relationships, or forced catch-up volume.
- Cap daily rewardable repeats by quest identity and evidence type.
- Make all formulas inspectable in a “Why did I receive this?” view.
- Prefer progress bars, capability milestones, and player-chosen collections over variable-ratio rewards.

Research supports modest benefits from gamification for physical activity, but the effects are not a justification for manipulative design. A 2024 systematic review found only small average improvements, and earlier reviews report mixed evidence. The practical implication is to use feedback, planning, self-monitoring and real rewards as support for action—not as an engagement trap. [Digital-health gamification meta-analysis](https://pubmed.ncbi.nlm.nih.gov/39764571/), [health and wellbeing review](https://pubmed.ncbi.nlm.nih.gov/30135818/), [behaviour-change-technique review](https://pubmed.ncbi.nlm.nih.gov/27707829/).

## Decision architecture

```text
User action / approved signal
          ↓
Consent + provenance check
          ↓
Immutable activity event
          ↓
Deterministic lifecycle, planning and reward engine
          ↓
Quest receipt, XP/coin ledger, lane progress, inventory
          ↑
AI proposal or explanation (optional, non-authoritative)
```

The deterministic engine is authoritative. AI can propose quest wording, a plan, a reflection prompt, a category candidate, or an explanation. It never directly writes state, awards a reward, accesses a connector, or decides consent.

Every decision-worthy event needs: event ID, timestamp, source, consent ID when applicable, rule/model version, input summary, decision, and a human-readable explanation. This makes mistakes debuggable and lets users challenge or delete data.

### AI roles

- **Strata on the desktop:** long-context planning, goal decomposition, structured suggestions. Output is validated and may fall back to rules.
- **OLE's 4 GB GPU / laptop workers:** bounded local classifiers, small structured review jobs, or queued candidate generation. Treat every output as untrusted until the deterministic validator accepts it.
- **No model:** payment, account, consent, permission, reward, safety, and deletion decisions.

## Mobile and desktop signal roadmap

Signals are optional enrichments, never prerequisites for progress. Manual evidence must remain a complete first-class path.

| Signal | Product use | Minimum viable privacy boundary |
|---|---|---|
| Contacts | player chooses a relationship circle or reminder target | read/display only after explicit feature-level consent; do not upload a contact book by default |
| Messages/calls | player records an intentional connection | do not read message bodies or infer relationship quality from communications; do not request SMS/call-log access for MVP |
| Transactions | player reviews their own category totals and sets a money quest | manual import first; later use a regulated consent flow, not bank credentials or scraped notifications |
| Workout video | on-device form/session feedback | process on device; raw video stays local and is deleted by default; no diagnosis or injury claim |
| Health/activity data | activity/recovery summary for the player | least-privilege Health Connect/HealthKit permissions; store derived summaries only when needed |
| Desktop focus clock | player-owned work session record | local timer first; explicit start/stop; no background surveillance or keystroke logging |

For Android, Health Connect requires specific data-type permissions plus an in-app privacy rationale; only request the types a feature genuinely uses. Google Play also treats health data and SMS/message permissions as sensitive and restricts some SMS permissions. [Health Connect integration](https://developer.android.com/health-and-fitness/health-connect/get-started), [Health Connect data types](https://developer.android.com/health-and-fitness/health-connect/data-types), [Android data-use declarations](https://developer.android.com/privacy-and-security/declare-data-use).

For Indian financial integrations, the target model is a consented Account Aggregator flow. RBI materials require explicit, purpose-bound consent and revocation capability; an AA must not access a customer’s authentication credentials. [RBI Account Aggregator directions](https://www.rbi.org.in/Scripts/BS_ViewREwiseDraftDirections.aspx?id=233).

## Consent is a product surface

Each connector gets its own consent screen before OS/platform permission:

1. What data is requested, in plain language.
2. The exact feature and benefit it enables.
3. Where processing happens: on device, Couch Life server, or model worker.
4. Retention period and whether raw data leaves the device.
5. A revoke control that stops future collection and explains deletion/export options.

Use just-in-time notices immediately before collection, not one blanket checkbox at onboarding. This follows FTC mobile-health guidance to obtain affirmative express consent and give clear notices for sensitive or unexpected data collection. [FTC mobile health best practices](https://www.ftc.gov/business-guidance/resources/mobile-health-app-developers-ftc-best-practices). A future multi-source health product may also trigger health-data breach obligations; obtain specialist legal review before launch. [FTC Health Breach Notification Rule guidance](https://www.ftc.gov/business-guidance/resources/complying-ftcs-health-breach-notification-rule-0).

## UX acceptance criteria for the first vertical slice

The next implementation should be judged by these outcomes, not by the number of game mechanics:

- A new player picks one or two lanes and gets a usable first quest in under 90 seconds.
- Today shows one primary quest, its smallest completion condition, and a recovery-safe alternative.
- Completing a quest creates one visible, explainable receipt and one immutable ledger entry.
- The player can inspect what changed, undo an accidental completion where the lifecycle permits it, and record partial/skip without shame.
- The interface is touch-first, keyboard accessible, reduced-motion safe, and does not overflow at 390 px.
- Rewards feel immediate but do not create an infinite feed, countdown pressure, or opaque chance mechanic.

## Phased plan — no feature is implied by this document

1. **Foundations:** decide the five-lane migration, define user-defined lanes, and publish event/reward schemas before changing player data.
2. **Quest receipt vertical slice:** improve one quest completion path: state confirmation, deterministic receipt, XP/coin ledger, optional accessible feedback, and a simple inventory view.
3. **Loadout:** add deterministic milestone items and a transparent coin shop; measure completion quality, recovery use, regret and opt-out—not just time in app.
4. **Personalisation:** add user-defined lanes and AI-generated proposals behind validation and explanation.
5. **Mobile signals:** ship one permissioned capability at a time, beginning with Health Connect summaries or a local focus timer. Add contacts, finance and video only after separate threat modelling, platform review, consent UX testing and deletion/export support.
6. **OLE decision workers:** introduce narrow, queueable candidate tasks with schema validation and provenance; never make OLE a hidden authority over player state.

## Explicit non-goals for the current UX work

- No background reading of contacts, messages, calls, notifications, bank credentials, screen contents or keystrokes.
- No medical diagnosis, therapy claims, investment advice, credit decisioning, relationship scoring, or automated outreach.
- No public leaderboard, social comparison pressure, paid randomness, loot boxes, or streak-loss punishment.
- No AI-controlled XP, coins, equipment, permissions, data retention, or deletion.
