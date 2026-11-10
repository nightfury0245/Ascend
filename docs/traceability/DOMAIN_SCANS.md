# Career and Workout scans traceability

**Trace ID:** `VISION-DOMAIN-SCANS`
**Status:** draft; documentation only; 2026-11-10

| ID | Requirement | Data/decision dependency | Required validation | Status |
|---|---|---|---|---|
| `REQ-SCAN-001` | Career Scan collects only current evidence, route and realistic rhythm in two short steps. | `DATA-DOMAIN-SCANS-001` | First-session usability sessions; resume/skip/reload tests. | draft |
| `REQ-SCAN-002` | Career sources are optional, consented, reviewable, removable and never scraped from LinkedIn. | Source-ingest contract | Consent/revocation/deletion/integration tests. | draft |
| `REQ-SCAN-003` | Career-to-Money is a visible candidate that requires acceptance. | Cross-lane lifecycle | Rejection/no-hidden-state tests. | draft |
| `REQ-SCAN-004` | Workout scan is a non-diagnostic readiness/profile flow with a pause/escalation path. | Health safety fields; clinical/legal review | Clinical-content review; safety route and copy tests. | blocked |
| `REQ-SCAN-005` | Workout and Health are distinct; sensitive constraints cross lanes only through player-chosen scope. | `health_planning_scope` | Privacy/access-control and planner tests. | draft |
| `REQ-SCAN-006` | Armor/weapon choices are cosmetic or transparent planning conveniences, never power multipliers. | `DATA-CLV1-003` | Reward and inventory contract tests. | blocked |
| `REQ-SCAN-007` | Scan drafts survive reload/offline use and visibly resolve conflicts. | Smart draft/cache contract | Offline, retry, conflict and idempotency tests. | draft |
| `REQ-SCAN-008` | AI emits proposals only and cannot persist a scan result or create a lane goal. | AI authority boundary; deterministic validator | Model-output, authorization and provenance tests. | draft |

## Deferred scope

`REQ-SCAN-REL-*` does not exist yet. Relationship scanning, contact import, communication analysis and relationship scoring are excluded until their own vision, privacy and threat-model record is approved.
