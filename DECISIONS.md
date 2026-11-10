# Decisions

Format: ID · decision · reason · trade-off · status (Proposed = awaiting Phase 1 approval)

| ID | Decision | Reason | Trade-off | Status |
|---|---|---|---|---|
| D01 | Keep the September architecture docs; extend rather than replace them | They already encode modular monolith, deterministic planning, auditable decisions | Domain model needs a game-layer extension (see DESIGN_BRIEF §10) | Proposed |
| D02 | Separate Level/XP (effort) from Skill states, Attributes and Rank (proven capability) | Product docs require activity rewards to be separate from capability assessment | Two progress concepts to learn | Proposed |
| D03 | ~~Use prompt.txt's 7-state ladder~~ **Superseded by D24** | — | — | Superseded |
| D04 | Rank rises only through Trials (plus one external signal for overall rank) | Keeps rank honest and meaningful | Rank moves slowly by design | Proposed |
| D05 | No penalty mechanics. Missed days trigger a Recovery Protocol: no backlog, no lost level, no skill decay | "Recovery without guilt" (product §6, Solo Leveling doc) | Departs from the source material's Penalty Zone | Proposed |
| D06 | Continuity ("44 of 47 days active") replaces streaks | One bad day can't wipe out progress | Less loss-aversion pull | Proposed |
| D07 | Daily clear = core quests only. Bonus, challenge and exploration quests are labelled "never counts against you" | prompt.txt §8 | — | Proposed |
| D08 | Minimum Clear under 30 minutes: pick one of three small quests | prompt.txt §34 | — | Proposed |
| D09 | One sealed Exploration quest opens after the daily clear | Curiosity and novelty pull (product §6) | Needs a supply of varied quest formats | Proposed |
| D10 | Biggest celebration is for skill advances; level-up gets a small acknowledgement | Celebrate capability, not activity | Level-ups feel less dramatic | Proposed |
| D11 | Self-ratings are shown dashed/unverified until calibration quests measure them | Removes the incentive to inflate; honest baseline | Day 1 shows lower numbers | Proposed |
| D12 | Attribute development is derived from verified skill states and can't be edited directly (priorities can) | Evidence-backed progression | Less user control over numbers | Proposed |
| D13 | Every adaptation is written to the System Log with reasons and expected outcome. Each debrief shows "What the System will change" | prompt.txt §31–32 | — | Proposed |
| D14 | Debrief has at most 4 taps; "how did you get there" only for problem-solving quests; failure reason only when not cleared | Proportionate feedback (product §4E) | Less data per quest | Proposed |
| D15 | Planner is deterministic; AI only proposes candidates, interpretations and explanations, which are validated | Existing architecture principle | AI can't directly "surprise" the plan | Proposed |
| D16 | Protected commitments are hard constraints and can host a quest as a life slot (gym → Health, dinner → Connection) | Integrates fitness without stealing study time | Needs a protected-time table | Proposed |
| D17 | Parked goals are Dormant main quests: visible, but they issue no quests | prompt.txt: startup and master's parked | — | Proposed |
| D18 | Mobile shows today's quests first with a compact status strip | "What should I do today?" comes first | Status window is below the fold on mobile | Proposed |
| D19 | Inspiration only: no Solo Leveling names, characters, logos, art or sounds. Generic terms (Player, System, Quest, Rank) | IP safety | — | Proposed |
| D20 | Prototype is an isolated single HTML file in `design/prototype/`, vanilla JS, disposable | Phase 1 constraint; no production code | Not reusable | Done |

## v2: Complete Human attribute system (8 Nov 2026)

| ID | Decision | Reason | Trade-off | Status |
|---|---|---|---|---|
| D21 | Six fixed attributes (Health, Wealth, Wisdom, Connection, Character, Contribution) are the top of the IA. "Attributes" replaces "Skills" in navigation, second position | Your spec: attributes are the foundation, not dashboard categories | Engineering detail now sits two levels deep | Proposed |
| D22 | Purpose = North Star (statement, ≤3 values, aspiration). Unscored; shown above Status; every quest names the value it serves; used for planner tie-breaks and neglect suggestions | Your spec: guide everything, no competing bar | Value tagging needs authoring or AI | Proposed |
| D23 | Hierarchy: Attribute → Skill → optional Specialisation → Quest → Evidence. Evidence attaches to exactly one skill or specialisation | Your spec: no double counting | Cross-cutting work must pick one home | Proposed |
| D24 | Generic 7-state ladder (Undiscovered, Aware, Learning, Practicing, Capable, Proven, Mastered). Domain milestones (interview-ready, production-capable) become rules on specialisations | Works for every attribute | Replaces prompt.txt's engineering labels | Proposed |
| D25 | Engineering capability lives under Wealth › Earning Power as specialisations; explaining aloud credits Wisdom › Communication | Your main quest is an earning goal | See Q1 | Proposed, open (Q1) |
| D26 | Character progresses on pattern evidence only (consistency, returns after breaks, honest debriefs, kept commitments), recorded once per day or week | Avoids double-counting quest content | Character has no quests in V1 (Q3) | Proposed, open (Q3) |
| D27 | Priorities: Focus (max 2), Grow, Maintain, Dormant. Neglect notice after 10 days (Grow) or 14 days (Maintain); never for Focus or Dormant. Actions: add a quest, not this week, set Dormant | Your spec: suggest, don't impose balance | Thresholds need tuning | Proposed |
| D28 | XP and Level per attribute plus Player total. Development (radar, 0–100) is evidence-only. Rank via trials, overall rank needs 2+ attributes and an external signal | Keeps effort, capability and proof distinct | Three measures to explain (Chronicle does it in 3 sentences) | Proposed |
| D29 | Development score = verified state points ÷ maximum for the attribute's skills; undiscovered count as 0 so awakening never lowers it | Honest, monotonic | Custom skills change the denominator; decide in Phase 2 | Proposed |
| D30 | 35 skills use progressive disclosure: onboarding asks which to awaken; the rest stay Undiscovered and can be awakened later | Onboarding stays under 10 minutes | Some areas start invisible | Proposed |
| D31 | Focus time budget covers deliberate practice; life slots (gym, dinner) host Health and Connection quests outside it | Whole-life quests without stealing study time | Needs a life-slot model | Proposed |
| D32 | Intimacy private by default (no radar, reports or AI); Mental Well-being self-reported, never diagnosed; Connection quests are invitations with modest XP | Privacy is non-negotiable; product forbids diagnosis | Less data for the planner | Proposed |
| D33 | Each attribute has a fixed identity colour and glyph used only for identity; state is carried by text and form; low-fi greys them | Six hues would otherwise collide with semantic colours | Colour alone never signals state | Proposed |

## Phase 2: MVP engineering (8 Nov 2026)

| ID | Decision | Reason | Alternatives considered | Status |
|---|---|---|---|---|
| D34 | Keep the approved stack (FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16, React + TS + Vite). Installs get enabled; until then build only dependency-free parts | Your choice; avoids rework | Starlette + SQLite now (rewrite storage/API later); untested code | Accepted |
| D35 | Host on your dedicated server laptop with Docker Compose behind your Cloudflare Tunnel; no inbound ports | Your setup; private and free | VPS; PaaS | Accepted |
| D36 | Monorepo: `backend/`, `frontend/`, `deploy/`, `docs/`; keep `design/` and `architecture/` as reference | One place for one product | Separate repos per client | Accepted |
| D37 | Domain core is stdlib-only pure functions; the clock and data are passed in | Identical results for every client; trivially testable; survives framework changes | Logic inside services/ORM models | Done |
| D38 | Day rollover runs lazily on the Player's first request of a new local day, idempotently | No scheduler, queue or extra container | Celery/cron | Accepted |
| D39 | Sync via an `events` outbox and `GET /sync/changes?since=`; no WebSockets in the MVP | Enough for future offline clients; SSE can be added on top | WebSockets now | Accepted |
| D40 | Optimistic concurrency (`version` + `If-Match` → 409) and an `Idempotency-Key` header on write actions | Multi-device safety and retry-safe phone writes later | Last-write-wins | Accepted |
| D41 | Argon2id passwords; 15-min access JWT + rotating hashed refresh token per device; refresh in HttpOnly cookie with CSRF double-submit for the website; single-owner first-run setup, registration closed | Secure, simple, ready for phone and wall devices | Server sessions only; OAuth provider | Accepted |
| D42 | Specialisations are child skills (`parent_id`), so evidence always points at exactly one skill | Enforces single credit in the schema | Separate specialisation table | Accepted |
| D43 | Development score = mean of the top K verified states ÷ 6 × 100, K = catalogue skills in the attribute | Never drops when a skill is awakened or added | Mean over all skills (penalises awakening) | Done |
| D44 | Default skill ladder rules (Aware 1 item; Learning 2 in 60 d; Practicing 5 at difficulty ≥2 on ≥3 days; Capable 5 of last 7 at difficulty ≥3 with no help on ≥4 days; Proven 1 proof; Mastered 2 proofs + 1 trial); per-skill overrides allowed | Life-wide default, hard to farm | Bespoke rules per skill only | Done |
| D45 | Timeline planner: free windows = waking hours minus all protected blocks; life quests only in hosting blocks, clear of others; sleep, work and leisure never host | Hard guarantee against scheduling over commitments | Minutes-only budgeting | Done |
| D46 | XP formula and all constants in `ProgressionConfig`, overridable; duration uses the estimate, not actual time | Configurable; can't be gamed by stretching | Actual-time XP | Done |
| D47 | Rank: D 1 trial; C 3 trials across 2 attributes + 1 proof; B 6/3/3; A 10/4/5; S 15/5/8. Trials are challenge quests marked `is_trial` | Rank requires breadth and real-world proof | XP-based rank | Accepted |
| D48 | Production visual design: Direction A (Holo) identity with B's calmer metadata, as recommended. You approved the prototype without choosing, so this is assumed; tell me if you prefer B | Matches the brief; calmer for daily use | Pure A; pure B | Assumed |
| D49 | Open questions Q1–Q5 resolved with the recommendations you approved: engineering under Wealth › Earning Power; deep content for Focus attributes; Character pattern evidence plus optional reflection evidence; modest XP for Connection, Intimacy private and outside XP; measurable trials | Approval of the design | — | Assumed |
| D50 | Enums stored as text + CHECK constraints | Easy migrations | Native PG enums | Accepted |
| D51 | AI off by default; one OpenAI-compatible gateway; outputs are validated proposals only | MVP must work without inference | AI in the core loop | Accepted |
| D52 | Seed content is life-oriented only (generic starter templates). Your engineering quests are your data, entered through onboarding or goals | "Life-oriented rather than career-oriented" | Seed the prototype's career data | Accepted |
| D53 | The server laptop runs Linux; the runbook targets Docker Engine + compose plugin on Linux, backups scheduled by the compose backup service | Your answer | Windows + Docker Desktop | Accepted |
| D54 | `cloudflared` stays on the host (already running). Compose publishes nginx only on `127.0.0.1:8080`; the tunnel's public hostname points to `http://localhost:8080` | Reuse your working tunnel; nothing exposed to the LAN | cloudflared as a compose service | Accepted |
| D55 | Local git repository in `progress-tracker` (branch `main`), one commit per completed step, no remote yet | Your choice; history and rollbacks without a hosted service | Private GitHub repo | Accepted |
| D56 | The skill-advance bonus (+50 XP) is paid only for reaching Practicing or higher, and only on the skill the quest credited | Specialisations otherwise let one quest farm several bonuses | Bonus on every state change | Done |
| D57 | At day rollover, unused System suggestions (template quests) expire; the Player's own unfinished quests go back to the pool for the planner | Suggestions shouldn't pile up; your own quests shouldn't vanish | Expire everything (no backlog at all) | Done |
| D58 | Fonts are self-hosted (`@fontsource`); the site loads nothing from third parties, so the CSP is `'self'` only | Privacy and a strict CSP | Google Fonts | Done |
| D59 | Insights are computed on read from current data; only dismissals are stored (`insight_dismissals`) | Always current, nothing to keep in sync | Stored insight rows regenerated daily | Done |
| D60 | "Gone quiet" is counted from your start date, not from "never" | Day one told you all six attributes were neglected | Grace period constant | Done |
| D61 | A quest you add for today replans today immediately, and your own quests for today outrank System suggestions (+0.5 score). If it still doesn't fit, you're told why | Adding "today" and not seeing it felt broken | Insert without replanning (could exceed capacity) | Done |
| D62 | A replayed refresh token is forgiven for 30 s (the previous response was lost, e.g. page reload), then treated as theft | Reloading at the wrong moment signed you out | No grace; longer grace | Done |
| D63 | Database work commits before the response is sent (`scope="function"` session) | FastAPI's default committed after replying, so a fast next request could miss your write | Commit inside every service | Done |
| D64 | `tzdata` ships with the backend; any IANA name, including legacy aliases, is accepted | Chrome reports `Asia/Calcutta`; slim images have no zone data | Map aliases by hand | Done |
| D65 | On phones the skill constellation becomes a vertical list with the same nodes | No sideways scrolling at 390 px | Zoomable canvas | Done |
| D66 | Backups run in their own compose service (daily loop, `pg_dump -Fc`, verified, 14 days, optional `age`). Restore is a single documented command | No host cron to set up; restore tested | Host cron; volume snapshots | Done |
| D67 | Changing your password signs out every other session | A lost phone keeps no access after a password change | Keep sessions | Done |
| D68 | After signing in, you return to the page you were on | Expected behaviour on a reload or expired session | Always land on Status | Done |
| D69 | The database password reaches the backend as its own setting (`DATABASE_PASSWORD`), not inside `DATABASE_URL` | A password with `@` broke the URL on the first deploy; generated passwords can contain anything | Require URL-encoding in `.env` | Done |
| D70 | Core Lanes V1 replaces the six attributes with Money, Career, Relationships, Workout and Health. Migration `0002` maps legacy data where possible and drops the rest (Character, creativity, perspective, service, impact); see `docs/data/CORE_LANES_V1_MIGRATION.md` | Your instruction: map if possible, drop if not | Reset; legacy/new coexistence | Done (branch) |
| D71 | The lossy map-or-drop policy applies to Core Lanes V1 only. Every later migration is closed: self-contained, data-preserving, reversible and tested on legacy rows | Your instruction | Lossy migrations when convenient | Accepted |
