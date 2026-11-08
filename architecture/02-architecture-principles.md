# High-Level Architecture Principles

## 1. Modular Monolith (Not Microservices)
As specified in constraint #46: "Do not build microservices. Use a modular monolith."

**Rationale**: This is a personal application. Complexity must be justified by an actual requirement. Microservices introduce operational overhead (service discovery, inter-service communication, distributed tracing, eventual consistency) that is unwarranted for a single-user personal productivity tool.

**Implementation**:
- Single deployable unit (Docker container)
- Clear module boundaries within the codebase
- Each major domain (goals, planning, journal, interviews, etc.) as a separate Python package/module
- Shared kernel for cross-cutting concerns (auth, logging, observability)
- Database schema reflects module boundaries via table prefixes or schemas
- Internal communication via function calls, not network calls

## 2. Separation of Concerns (Layered Architecture)
Follow the specified layering:
```
Frontend (React/Vite) 
    ↓
API Layer (FastAPI routers/endpoints)
    ↓
Application Services (Use cases, orchestration)
    ↓
Domain Logic (Business rules, entities, value objects)
    ↓
Repositories (Data access abstraction)
    ↓
PostgreSQL
```

**AI Services Isolation**:
```
AI Planner
AI Feedback Analyzer
AI Weekly Reviewer
AI Journal Analyzer
    ↓
LLM Provider Abstraction Layer
    ↓
Configured Provider (OpenAI-compatible, Anthropic) OR AI Gateway
```

## 3. AI Abstraction & Deterministic Preference
- **Never** rely on free-form LLM output for core application state
- Use deterministic algorithms wherever possible (scheduling, progress calculations, skill scoring, time budgeting, streaks, goal prioritization)
- Use LLM only where it adds genuine value:
  - Interpreting free-form feedback
  - Summarizing weekly performance
  - Extracting lessons from engineering journal entries
  - Generating candidate goals
  - Explaining why the plan changed
  - Suggesting experiments
  - Converting observations into actionable tasks
- **Validate all AI-generated output against schemas**
- **Provider abstraction** to allow swapping LLMs or using gateways
- **Fallback deterministic logic** when AI is unavailable or produces invalid output

## 4. Data Integrity & Auditability
- Every major automatic plan adjustment must be recorded (Planning Decisions table)
- Explainability: Every adaptive decision must have a human-readable reason
- Immutable audit trail for goal lifecycle (original dates, rescheduled dates, state transitions)
- Consistent UTC timestamps throughout
- Soft deletes where appropriate (with deleted_at timestamps)

## 5. Security by Design
- Defense in depth: authentication, authorization, input validation, output encoding
- Secure password hashing (bcrypt/scrypt)
- Session/JWT with short expiration and refresh tokens
- Environment-based secrets (never committed to Git)
- SQL injection protection via ORM/parameterized queries
- Rate limiting on API endpoints
- AI prompt injection protection: treat all user input as untrusted data
- Structured logging without sensitive information
- HTTPS enforcement

## 6. Observability & Monitoring
- Structured logging (JSON format) with request IDs
- Health endpoints (/health, /ready)
- Database connectivity checks
- AI service monitoring: latency, token usage, cost, failure rates
- Business metrics: goal completion rates, planning generation time, user engagement
- Error tracking and alerting foundations
- Design for integration with Prometheus/Grafana (metrics endpoint)

## 7. Performance & Scalability (Personal Scale)
- Optimize for single-user performance (<100ms API responses, <2s page loads)
- Efficient database queries with appropriate indexing
- Caching strategies for expensive computations (skill calculations, plan generation)
- Background job processing for non-urgent AI tasks (weekly analysis, journal summarization)
- Horizontal scaling readiness (stateless services, shared-nothing architecture)

## 8. Maintainability & Evolvability
- Clear module boundaries and dependency direction (dependencies point inward)
- Comprehensive automated testing (unit, integration, contract)
- Database migrations with rollback capability
- Configuration via environment variables
- Feature flags for gradual rollouts
- Documentation of architectural decisions (ADRs)
- Backward compatibility considerations for API changes

## 9. User Experience Principles
- Mobile-responsive design
- Keyboard navigation support
- Dark/light mode preference
- Minimal cognitive load: progressive disclosure
- Fast feedback loops: immediate validation, optimistic UI updates
- Error prevention and helpful error messages
- Accessibility considerations (WCAG AA)

## 10. Anti-Fragility & Sustainability
- Anti-burnout logic: prevent workload escalation, protect sleep/exercise/leisure
- Recovery mode for low energy/high stress periods
- Minimum viable day to prevent streak breaking
- Sustainable capacity tracking vs. maximum productivity
- Difficulty adjustment before volume increase
- Explicit workload limits based on user input

## 11. Technology Choices Justification
- **React/TypeScript/Vite**: Modern frontend ecosystem, excellent DX, fast rebuilds, type safety
- **FastAPI**: High performance, automatic OpenAPI docs, Pydantic validation, async support
- **PostgreSQL**: Robust, feature-rich, JSONB support for flexible evidence, strong consistency
- **Docker/Docker Compose**: Consistent dev/prod environments, simple deployment
- **Nginx**: SSL termination, static file serving, reverse proxy, rate limiting
- **Pytest**: Mature Python testing ecosystem
- **Avoid**: Over-engineering, unnecessary dependencies, premature abstraction

## 12. Implementation Approach
- **Vertical Slices**: Each slice delivers end-to-end functionality (UI → API → DB)
- **Walking Skeleton**: Early end-to-end trace (login → see dashboard)
- **Incremental Growth**: Add features slice by slice, each leaving system runnable
- **Technical Debt Awareness**: Track and pay down debt continuously
- **Definition of Done**: Code, tests, documentation, deployment readiness

## Decision Rationale Summary

| Principle | Why This Choice |
|-----------|-----------------|
| Modular Monolith | Avoids operational complexity unjustified for personal app |
| Layered Architecture | Clear separation, testability, maintainability |
| Deterministic Core | Predictable behavior, easier testing/debugging, regulatory compliance |
| AI Abstraction | Vendor lock-in prevention, fallback reliability, testability |
| UTC Timestamps | Avoids timezone confusion in global context |
| Structured Logging | Enables log aggregation and analysis |
| Health Checks | Enables orchestration and monitoring |
| Environment Config | 12-factor app principles, security |
| Vertical Slices | Early value delivery, risk reduction |