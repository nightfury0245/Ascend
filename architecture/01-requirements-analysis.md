# Requirements Analysis: Engineering Cockpit

## 1. Core Purpose
Build a **personal adaptive career operating system** called "Engineering Cockpit" that helps a 4-year experienced software engineer become interview-ready for strong SWE/backend/platform/AI engineering roles (₹40L+ target within ~10 months, interview readiness in ~6 months).

**Key Philosophy**: "Optimize for capability and evidence, not activity."

## 2. Primary System Loop
```
Long-term Goals → Current Capability → Plan → Daily Goals → Execution → Feedback → Evaluation → Plan Adjustment → Next Daily Goals
```

The system continuously answers 8 questions:
1. What should I do today?
2. Why am I doing it?
3. Did I actually do it?
4. How difficult was it?
5. What did I learn?
6. Where am I weak?
7. Is the current plan working?
8. What should change tomorrow/next week?

## 3. Major Areas (Three Pillars)

### Career
- Interview preparation, DSA, System design, Backend engineering, Distributed systems, Cloud/infrastructure, AI systems, Production engineering, Job applications, Interview performance

### Engineering Evidence
- Engineering journal, Architecture decisions, Experiments, Performance tests, Production problems, Technical learnings

### Personal Execution
- Daily goals, Bonus goals, Weekly goals, Weekly reviews, Feedback, Energy/focus tracking

## 4. Core Domain Concepts

### Long-Term Goals
- Title, description, priority, target date, success criteria, category, status, measurable metrics
- Hierarchical (sub-goals supported)
- Example hierarchy: Career Goal → DSA/Arrays/Trees/Graphs/DP, System Design, Backend/Python/PostgreSQL/Redis/Kafka, Interview/Mock/Applications

### Capability Model (Evidence-Based, Not Percentages)
States: Unknown → Familiar → Learning → Practicing → Can solve/build independently → Production capable → Interview ready
- Evidence drives confidence calculation
- Example: Graph Algorithms: Practicing, 18 problems solved, 11 independent, 4 hints, 3 solution, avg 34 min, last 5: 4/5 independent

### Daily Planning Engine
- Inputs: available time, priorities, weak areas, overdue items, recent performance, deadlines, fatigue, completion rates, failure patterns, long-term objectives
- Outputs: Core Goals (minimum required) + Bonus Goals (optional, 1-3 max)
- Time budget enforcement (never exceed available time)
- Task duration estimates with overhead

### Adaptive Planning Engine
- Dynamically adjusts based on feedback (e.g., if graph success rate improves, reduce graph practice; if DP weak, increase exposure)
- Weekly allocation dynamically calculated from: goal importance, weakness, deadline proximity, recent performance, user feedback

### Feedback Collection (Lightweight)
- Completed: Yes/Partial/No
- Difficulty: 1-5
- Confidence: 1-5
- Time: actual minutes
- Needed help: None/Hint/Solution
- Energy: Low/Medium/High
- Optional: "What made this difficult?"

### Failure Classification
Reasons: Too difficult, Too much workload, Poor estimation, Low energy, Interrupted, Didn't understand prerequisite, Lost motivation, Badly designed goal, External event
- System uses failure reasons to adjust future plans (e.g., 3 consecutive misses due to work exhaustion → reduce workload)

### Adaptive Difficulty
- DSA: Easy/Medium/Hard
- System Design: Introductory/Intermediate/Advanced
- Backend: Concept/Small implementation/Production-style
- Dynamic adjustment based on independent success rate and average time

### Weekly Planning & Review
- Weekly plan with allocation percentages
- Weekly review with structured questions → Wins/Problems/Pattern/Adjustment/Next week

### Feedback-Driven Intelligence Model
Tracks: Skill strength/weakness, Learning velocity, Task completion probability, Estimated sustainable workload, Preferred study time, Energy patterns, Failure patterns

### AI Planning Layer
- Receives structured context, returns structured JSON
- Core goals, bonus goals, adjustments with reasons
- Validate all AI output against schemas
- Never rely on free-form LLM output for core state

### Planning Algorithm Scoring
Priority × Weakness × Deadline urgency × Recent performance × Learning value × Historical completion probability × Available time
- Deterministic scoring engine first, LLM recommendations evaluated by deterministic layer

### Goal Lifecycle
Generated → Accepted → Started → Completed/Partial/Failed → Feedback collected → Evaluated → Learning signal → Future plan adjusted
- Support rescheduling with audit trail (original date + rescheduled date)

### Engineering Journal
Structured fields: Title, Problem, Context, Constraints, Options, Decision, Reasoning, Implementation, Failure, Measurement, Result, Lessons, Tags, Related skills
- AI analyzes for patterns (weaknesses, interview stories)

### Interview Tracker
Company, Role, Date, Stage, Result, Questions, DSA/System design/Backend/Behavioral performance, Feedback, Weaknesses, Follow-up actions
- Extracts recurring weaknesses → recommendations

### Application Tracker
Company, Role, Location, Compensation, Application date, Stage, Status, Interview dates, Referral, Resume version, Notes
- Conversion metrics: Applications → Recruiter screens → Technical interviews → Final rounds → Offers

### Dashboard (North Star + Context)
- Interview readiness (with calculation explanation)
- Current focus, Today's core/bonus goals, Weekly progress, Skill weaknesses, Recent wins, Upcoming interviews, Application pipeline, Engineering evidence

### Personal Scoreboard (Self-Comparison Only)
- DSA independent solve rate, System design sessions, Backend projects, Production engineering evidence, Mock interviews, Applications, Interview conversion, Weekly consistency

### Minimum Viable Day & Recovery Mode
- Fallback: 20 min (1 DSA OR 20 min system design OR review 1 concept)
- Recovery mode: reduce workload, eliminate bonus, prioritize most important, avoid difficulty increase, allow rescheduling, explain adjustment

## 5. Technical Constraints & Architecture Requirements

### Stack
- Frontend: React, TypeScript, Vite, modern component library, responsive
- Backend: Python, FastAPI, Pydantic, SQLAlchemy
- Database: PostgreSQL
- Infrastructure: Docker, Docker Compose, Nginx
- Auth: Secure session/JWT, protected APIs, env-based secrets
- Testing: pytest, frontend unit/component, API integration

### Architecture
- **Modular Monolith** (not microservices)
- Clear separation: Frontend → API Layer → Application Services → Domain Logic → Repositories → PostgreSQL
- AI services isolated: AI Planner, AI Feedback Analyzer, AI Weekly Reviewer, AI Journal Analyzer
- LLM Provider abstraction (OpenAI-compatible, Anthropic, configurable via env)
- AI Gateway compatible (OpenAI-style endpoint, configurable base URL)

### Observability
- Structured logs, request IDs, error logging, health endpoint, DB health
- AI request latency, token usage, cost, planning generation duration
- Design for Prometheus/Grafana (not required V1)

### Security
- Auth, authorization, SQL injection protection, input validation, XSS, CSRF, rate limiting, secret management, secure cookies/tokens, HTTPS, logging without sensitive data, AI prompt injection protection

### AI Safety
- User text as untrusted data
- Structured prompts, validate structured output
- Never let model directly mutate DB
- Application validates/authorizes all mutations

### UX Principles
- Clean, fast, minimal, data-oriented, dark/light mode, mobile-friendly, keyboard-friendly
- Home screen: "What should I do today?" → "How am I progressing?" → "What changed?"

### First-Time Setup ( < 10 min)
1. Define long-term career goal
2. Choose target timeline
3. Rate current capability
4. Define available weekly time
5. Define protected commitments (sleep, gym, work, leisure)
6. Create initial plan
7. Generate first daily plan

### Seed Data
- Sample goals, skills, DSA problems, weekly/daily plans, journal entries, applications, interviews

## 6. Architectural Constraints

| Requirement | Decision |
|-------------|----------|
| Microservices | **No** - modular monolith |
| Multi-tenancy | Not in V1, but code structured for it |
| Push notifications | Not in V1, design for it |
| LLM everywhere | **No** - deterministic algorithms preferred |
| LLM for core state | **Never** - validate all AI output |
| AI mutating DB | **Never** - application mediates all mutations |

## 7. Success Criteria (After 2-3 months)
1. What should I work on today?
2. Why am I working on it?
3. Am I improving?
4. What are my biggest weaknesses?
5. Is my workload sustainable?
6. What changed in my plan and why?
7. What evidence do I have that I'm becoming a stronger engineer?
8. Am I becoming more interview-ready?
9. What should I focus on next week?
10. What should I stop doing?

## 8. Implementation Slices (Vertical)
1. Authentication + database + basic dashboard
2. Goals + skills
3. Daily plans
4. Task completion + feedback
5. Adaptive planning engine
6. AI planning assistant
7. Engineering journal
8. Interview/application tracking
9. Analytics
10. Deployment + observability

---

## Ambiguities & Contradictions Identified

1. **Single-user vs multi-user**: Prompt says "private personal application" and "no multi-tenancy in V1" but also "structure code so multi-user support could be added later". Need to decide on user_id in all tables vs single-user assumption.

2. **AI Provider**: "OpenAI-compatible API" and "Anthropic" mentioned, but also "AI gateway/router such as OmniRoute". Need abstraction that works with both direct provider and gateway.

3. **Scheduling complexity**: Daily planner considers "available time", "energy", "gym", "workday" - but weekly planner has allocation percentages. How do these interact? Daily time budget vs weekly allocation?

4. **Goal hierarchy depth**: Prompt shows 3-level hierarchy. Is this fixed or arbitrary depth? Sub-goals of sub-goals?

5. **Skill evidence granularity**: "18 problems solved, 11 independent" - is each problem a separate evidence record, or aggregated? How to track "last 5 independent success"?

6. **DSA problem catalog**: Are problems predefined (e.g., LeetCode list) or user-defined? How does system know "medium graph problem"?

7. **System design topics**: Predefined curriculum or user-defined? How to track "design a URL shortener"?

8. **Interview readiness calculation**: "Explain how it is calculated" - need explicit formula combining multiple signals.

9. **Sustainable capacity tracking**: How to compute "estimated sustainable workload"? Rolling average? ML model?

10. **Energy/focus tracking**: Daily input? Morning/evening check-in? How integrated with planning?

11. **Protected commitments**: Sleep/gym/work/leisure - how do these constrain the daily planner? Fixed blocks?

12. **Resume version tracking**: In application tracker - how granular? File storage or just version string?

13. **Engineering journal AI analysis**: "What backend weaknesses appear repeatedly?" - semantic analysis needed, but prompt says avoid fake AI. What's the deterministic fallback?

14. **Weekly review automation**: "Then produce Weekly Analysis" - is this AI-generated or deterministic from data?

15. **Planning decision audit**: Every "major automatic plan adjustment" recorded. What constitutes "major"? Threshold-based?

16. **Recovery mode triggers**: "Low energy, High workload, Poor sleep, Multiple missed goals" - how many missed? What energy threshold? Explicit rules needed.

17. **Minimum viable day**: "Prevent system from interpreting one bad day as failure" - how? Streak protection? Separate metric?

18. **Seed data**: "Clearly mark seed data" - separate table? Flag column? Separate schema?

19. **LLM provider failure handling**: Timeout, rate limit, provider failure - fallback to deterministic planner? Cached plans?

20. **Data retention**: How long to keep daily plans, feedback, journal entries? GDPR/privacy considerations?

---

## Missing Domain Concepts

1. **Study Session / Pomodoro**: Time-blocking within a day, break tracking
2. **Resource Catalog**: Books, courses, papers, LeetCode problems - linked to goals/skills
3. **Mentor/Peer Feedback**: External feedback on mock interviews, code reviews
4. **Salary/Negotiation Tracker**: For offer stage tracking
5. **Reference Material**: Quick links to docs, cheatsheets for active study areas
6. **Streak/Calendar View**: Visual consistency tracking
7. **Export/Backup**: Data portability
8. **Tags/Categories**: Cross-cutting tags for goals, skills, journal entries
9. **Milestones**: Intermediate checkpoints within long-term goals
10. **Experiment/Spike**: Time-boxed exploration (distinct from journal entry)