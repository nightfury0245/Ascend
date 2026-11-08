# The System: Phase 1 Design Brief (v2, Complete Human)

Status: **Awaiting approval.** No production code has been written.
Prototype: `design/prototype/index.html` (published as a private claude.ai artifact, version "v2").
Revision: 8 Nov 2026. v2 adopts the Player Attribute System specification: six attributes, Purpose as North Star.

---

## 1. Product interpretation

The Player develops as a **complete human** across six fixed attributes:
**Health · Wealth · Wisdom · Connection · Character · Contribution.**

**Purpose** is the North Star. It's set in onboarding as a statement, up to three values and an aspiration. It is not scored or drawn as a bar. It steers quest suggestions, breaks planner ties, and appears on every quest as "Serves your North Star value: Freedom".

Hierarchy: **Player → Attribute → Skill → Specialisation (optional) → Quest → Evidence.**

| Level | Example | Notes |
|---|---|---|
| Attribute | Wealth | Fixed six. Each has its own colour, glyph, epithet, skill tree, quests, XP, development score and history |
| Skill | Earning Power | The spec's 35 skills, editable: rename, add custom, awaken undiscovered |
| Specialisation | Graphs | Optional, user- or AI-defined. Evidence rules live here when a skill is broad |
| Quest | Graph Gate | Belongs to one attribute and credits one skill or specialisation |
| Evidence | "Course Schedule, independent, 26 min" | Credited to **exactly one** skill or specialisation |

## 2. Why the Player opens the app

These five pulls carry over from v1:
- A reason grounded in your own evidence.
- A visible next unlock.
- A sealed exploration quest.
- Proof celebrated over points.
- An immediate "What the System will change".

v2 adds two:

- **A whole-life shape.** The hexagon is your shape, and it changes when you prove something new. Tapping any axis opens that attribute.
- **A System that notices without nagging.** When an attribute you chose to grow or maintain goes quiet, the System raises one notice with three options: add a small quest, not this week, or set it to Dormant. Dormant attributes never trigger it.

## 3. Progress model: three measures, no double counting

| Measure | Moves when | Shown as |
|---|---|---|
| **XP and Level** (per attribute, plus Player total) | You complete meaningful quests. Effort, difficulty, independence, consistency | Attribute Lv bars; Player Lv |
| **Development** (per attribute, 0–100, the radar) | Skills or specialisations advance on evidence rules | Radar axes, attribute score |
| **Rank** (per attribute trials, plus overall) | You clear Trials. Overall rank needs trials in 2+ attributes plus one external signal | Rank badge |

- **Generic skill ladder:** Undiscovered → Aware → Learning → Practicing → Capable → Proven → Mastered. Domain milestones become rules on a specialisation. For example, Graphs is Capable when "5 of your last 7 unseen medium solves are independent", and Proven when "used in a real interview or production task".
- **Development score:** verified state points ÷ maximum for the attribute's skills. Undiscovered skills count as 0, so awakening a skill never lowers the score. Self-rated points are drawn dashed and not counted.
- **Single credit:** a quest names one skill or specialisation, and its evidence goes only there. A main quest has one primary attribute and may say it "also builds" others; those other attributes receive evidence only from their own quests. Example: the Whiteboard Echo quest is technical, but it credits Wisdom › Communication, not Earning Power.
- **Character uses pattern evidence:** consistency, returning after breaks, honest debriefs, kept commitments. It's computed from behaviour over days and weeks and recorded once per day or week, never from a quest's content, so it can't double-count.
- **Anti-farming:** help multipliers (alone 1.0, hint 0.75, solution 0.5), calibration exempt, diminishing returns for repeated below-level work.

## 4. Personalisation without forced balance

- **Attribute priorities:** Focus (max 2), Grow, Maintain, Dormant. They set the planner's weights and the neglect thresholds (Grow 10 days, Maintain 14 days, none for Focus or Dormant). Every change is logged.
- **Development areas:** onboarding asks which skills to awaken. The rest stay *Undiscovered* (progressive disclosure, so 35 skills never overwhelm).
- **Skills:** add custom skills, rename them, add specialisations.
- **Goals:** main quests per attribute, editable; parked goals become Dormant main quests.
- **Balance language:** reports compare evidence with *your* priorities ("Wealth produced 53% of evidence, matching its Focus setting"), never with an equal split.

## 5. Information architecture (attributes are the spine)

```
Status       North Star · System notices (neglect) · Daily quest (core across attributes, life quests in protected slots,
             optional, sealed) · Status window with clickable hex radar + six attribute rows · Next unlock · What changed
Attributes   Overview (large radar + six attribute cards) · Health · Wealth · Wisdom · Connection · Character · Contribution
             └ each: identity header, priority, development, Lv/XP · skill constellation · skill/specialisation detail
               (ladder, rule progress, evidence ledger) · attribute quests · history chart + its System Log entries
Quests       Today + tomorrow's draft · Main quests grouped by attribute · Trials & rank
Chronicle    Weekly report (incl. evidence by attribute and balance note) · System log · Progression (level, development, rank, titles)
Player       North Star · Attribute priorities · Capacity and life slots · Privacy and notices
Flows        Awakening (onboarding) · Recovery · Quest run → Debrief → Reward → Skill advanced → Daily clear
```

Every quest row, log entry, main quest, trial and title carries its attribute's colour and glyph.

**Focus time vs life slots:** the planner's time budget covers deliberate practice. Protected time such as the gym or dinner can host Health and Connection quests without eating into it.

## 6. Primary journeys (all clickable)

1. **Awakening:** North Star (statement, up to 3 values, aspiration) → attribute priorities → first main quest → System proposes the attribute mapping, clear conditions, specialisations and chapters → choose development areas and rate a starting point (unverified) → focus time and life slots → registered at Rank E → calibration quests measure the real starting point.
2. **Daily loop (Day 47):** neglect notice → add "Call Home" → Graph Gate → debrief → reward (XP to Wealth, evidence credited once) → Graphs advances to Capable, Wealth development 44 → 47, trial unsealed → Index Autopsy → Tempo Run (Health, gym slot) → daily clear (Character › Discipline pattern updated once) → sealed Wisdom quest opens → Call Home clears the Connection notice.
3. **Exploring an attribute:** tap a radar axis → Wisdom page → switch to Wealth → specialisation DP (weak spot) → Connection: private Intimacy, awaken Community, add a custom skill → Character pattern explanation → change Contribution's priority (Focus limit enforced, change logged).
4. **Adapting the day:** Focus time and Energy controls re-plan live, with explanations.
5. **Recovery:** no backlog, no lost level, no attribute decay. The return itself becomes Character › Resilience evidence.
6. **Reflection:** weekly report with evidence by attribute, balance relative to priorities, and North Star prompts.
7. **New main quest:** Quests → Declare → System maps it to an attribute → it appears under that attribute.

## 7. Screen inventory (v2)

| # | Screen / state |
|---|---|
| 1–8 | Awakening: intro, North Star, priorities, main quest, interpretation, development areas + baseline, capacity + life slots, registered |
| 9 | Status (North Star, notices, daily quest, status window with radar and attribute rows, next unlock, what changed) |
| 10–12 | Status variants: low energy, Minimum Clear, recovery / rest day |
| 13 | Neglect notice (Connection, Maintain, 19 days) |
| 14 | Attributes overview (large radar, six cards) |
| 15–20 | Attribute pages ×6, each with header, constellation, detail, quests, history |
| 21 | Specialisation detail (rule, evidence ledger) |
| 22 | Private skill state; Undiscovered skill state; Add skill |
| 23 | Character pattern-evidence state; Dormant attribute state |
| 24–29 | Quest info, Focus run (with I'm stuck), Debrief, Reward, Skill advanced, Daily clear |
| 30–33 | Quests: Today + draft, Main quests by attribute, Trials & rank, Trial info |
| 34–36 | Chronicle: weekly report, System log, Progression |
| 37 | Player: North Star, priorities, capacity and life slots, privacy |
| 38 | Recovery: notice, recalibration |

## 8. Visual design

Visual directions are unchanged from v1: **A · Holo** (recommended identity), **B · Obsidian** (calmer, editorial), and **Low-fi**.

v2 adds an **attribute identity layer**:

| Attribute | Colour | Glyph |
|---|---|---|
| Health | #4FE3A1 | pulse line |
| Wealth | #F4C25B | rising line |
| Wisdom | #62A8FF | eye |
| Connection | #FF86B0 | linked rings |
| Character | #B392FF | shield |
| Contribution | #FF9B5E | spark |

- Attribute colours mark identity only: quest stripes, glyphs, radar vertices, attribute headers.
- State is always carried by text and form: "Weak spot" tag, dashed for unverified, cyan glow for near-advance.
- System cyan stays the interactive and progress colour.
- The low-fi mode greys all attribute colours to review structure alone.

Base tokens:

| Token | A · Holo | B · Obsidian |
|---|---|---|
| bg | #03060C | #06050B |
| ink / dim | #E4F2FF / #8EA8C4 | #F0EEFB / #A7A3C6 |
| accent / accent2 | #41DCFF / #2D6BFF | #A8DEFF / #8B7BFF |
| Display / Body / Data | Oxanium / IBM Plex Sans / JetBrains Mono | Cormorant Garamond / Manrope / IBM Plex Mono |

**Motion:** three orchestrated moments only (skill advance, daily clear, sealed reveal). Everything respects reduced motion.

## 9. Privacy and wellbeing guardrails

- **Intimacy** is private by default: hidden from the radar, reports and AI processing unless the Player opts in.
- **Mental Well-being** is self-reported, tracked as trends only, and never interpreted as a diagnosis.
- **Connection quests** are invitations ("Call Home, 10 minutes, no agenda"), never streaks or obligations. Their XP is modest.

## 10. Gaps the existing architecture docs need (updated)

The September docs remain the base. Required changes:

1. New entities:
   - `attributes` (fixed six plus per-player priority)
   - `skills` (parent attribute, custom / undiscovered / private flags)
   - `specialisations`
   - `skill_rules`
   - `state_transitions`
   - `evidence` (single FK to skill or specialisation, enforced by constraint)
   - `pattern_evidence` (Character, computed)
   - `xp_ledger` (append-only, per attribute)
   - `player_profile`
   - `purpose` (statement, values, aspiration)
   - `trials` / `trial_attempts`
   - `titles`
   - `daily_checkins`
   - `life_slots` (replacing the JSON protected commitments)
   - `neglect_notices`
2. `long_term_goals` gains `primary_attribute_id` and `also_builds[]`; the category enum is retired.
3. The 7-state skill enum becomes generic (Undiscovered … Mastered); prompt.txt's engineering states become rule text.
4. The multiplicative planning score becomes a weighted sum, with attribute priority and North Star value as factors and capacity and protected time as hard filters.
5. `task_feedback` adds `failure_reason` and `feel`.
6. "Streak" concepts become continuity.

## 11. Recommended technical direction (Phase 2, not started)

The stack is unchanged: React + TS + Vite, FastAPI + Pydantic + SQLAlchemy, PostgreSQL, Docker Compose, modular monolith, deterministic core with validated AI.

Backend modules: `player`, `purpose`, `attributes` (priorities, development score, neglect), `capability` (skills, specialisations, rules, single-credit evidence, pattern evidence), `quests`, `planner`, `adaptation` (System Log), `chronicle`, `ai`.

Development score, XP, transitions, neglect and rank are pure, unit-tested functions. AI interprets goals into attribute/skill mappings and proposes quests, and the deterministic layer validates every proposal against priorities, capacity and the single-credit rule.

## 12. What the prototype is

A disposable single HTML file with fictional seed data. Planner, XP, single-credit evidence, skill advance, neglect detection and priority limits work deterministically but are simplified. Nothing is saved.
