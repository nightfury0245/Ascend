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
| `REQ-SCAN-009` | Career route and skill selection is a tappable, versioned catalogue with Interview readiness available across paths. | Tap-first scan fields | Route/skill catalogue and keyboard/touch tests. | draft |
| `REQ-SCAN-010` | Workout uses broad body-zone constraints and sport-interest selection, never organ/pathology diagnosis capture. | Tap-first scan fields; clinical review | Safety, privacy and body-map selection tests. | blocked |
| `REQ-SCAN-011` | Illustrated canvases have accessible labelled alternatives and no gesture-only interaction. | Interactive scan UI | Keyboard, screen-reader, target-size and 390 px tests. | draft |
| `REQ-SCAN-012` | Tobacco/alcohol/substance tracking is optional Health scope, not required Workout input or model context. | Tap-first scan fields; clinical/privacy policy | Consent, isolation and no-advice tests. | blocked |

## Deferred scope

`REQ-SCAN-REL-*` does not exist yet. Relationship scanning, contact import, communication analysis and relationship scoring are excluded until their own vision, privacy and threat-model record is approved.
