# Career and Workout scans traceability

**Trace ID:** `VISION-DOMAIN-SCANS`
**Status:** draft; documentation only; 2026-11-10

| ID | Requirement | Data/decision dependency | Required validation | Status |
|---|---|---|---|---|
| `REQ-SCAN-001` | Career Scan entry is one screen: optional CV upload, one of four outcomes, one optional note; no taxonomy, confirmation page or AI checkbox (superseded by [Activation correction](../vision/ACTIVATION_CORRECTION_2026-11-10.md)). | `DATA-DOMAIN-SCANS-001` | First-session usability sessions; resume/skip/reload tests. | implemented on branch (not deployed): `scan-v2`; `scan.test.tsx`, `test_scans_api.py` |
| `REQ-SCAN-002` | Career sources are optional, consented, reviewable, removable and never scraped from LinkedIn. | Source-ingest contract | Consent/revocation/deletion/integration tests. | partly implemented (not deployed): CV upload keeps only a derived skill list + hash, removable (`test_cv_keeps_only_derived_skills_and_can_be_removed`). URL/LinkedIn sources and per-skill correction are not built. |
| `REQ-SCAN-013` | Choosing a Career outcome drafts the route automatically (AI Director, or the rules route as automatic fallback) with one real first mission; the player never picks a mode. | Activation correction | Auto-draft, fallback and setup-rejection tests. | implemented on branch (not deployed): `test_choosing_an_outcome_drafts_with_the_director_automatically` |
| `REQ-SCAN-014` | An unscanned Focus lane shows one prominent "Scan your Career" / "Scan your Body" card; scans never start a quest timer or earn XP. | Activation correction | Card and zero-XP tests. | implemented on branch (not deployed): `test_career_focus_gets_one_scan_card...`, `activation.test.tsx` |
| `REQ-SCAN-003` | Career-to-Money is a visible candidate that requires acceptance. | Cross-lane lifecycle | Rejection/no-hidden-state tests. | implemented on branch (OLE): money checkbox → draft goal; `test_money_candidate...` |
| `REQ-SCAN-004` | Workout scan is a non-diagnostic readiness/profile flow with a pause/escalation path. | Health safety fields; clinical/legal review | Clinical-content review; safety route and copy tests. | blocked |
| `REQ-SCAN-005` | Workout and Health are distinct; sensitive constraints cross lanes only through player-chosen scope. | `health_planning_scope` | Privacy/access-control and planner tests. | implemented on branch (OLE): `health_scope`; Health draft only when ticked |
| `REQ-SCAN-006` | Armor/weapon choices are cosmetic or transparent planning conveniences, never power multipliers. | `DATA-CLV1-003` | Reward and inventory contract tests. | blocked |
| `REQ-SCAN-007` | Scan drafts survive reload/offline use and visibly resolve conflicts. | Smart draft/cache contract | Offline, retry, conflict and idempotency tests. | implemented on branch (OLE): `scan_drafts` revision + 409 chooser; `scan.test.tsx` |
| `REQ-SCAN-008` | AI emits proposals only and cannot persist a scan result or create a lane goal. | AI authority boundary; deterministic validator | Model-output, authorization and provenance tests. | implemented on branch (OLE): `propose_scan_route` + `validate_ai_route`; acceptance only by the player |
| `REQ-SCAN-009` | Career route and skill selection is a tappable, versioned catalogue with Interview readiness available across paths. | Tap-first scan fields | Route/skill catalogue and keyboard/touch tests. | implemented on branch: `scan-v2`; the path map moved to the advanced "Explore paths" follow-up after a route exists; `test_scans.py` |
| `REQ-SCAN-010` | Workout uses broad body-zone constraints and sport-interest selection, never organ/pathology diagnosis capture. | Tap-first scan fields; clinical review | Safety, privacy and body-map selection tests. | blocked |
| `REQ-SCAN-011` | Illustrated canvases have accessible labelled alternatives and no gesture-only interaction. | Interactive scan UI | Keyboard, screen-reader, target-size and 390 px tests. | implemented on branch: icon tiles with text labels and descriptions, keyboard/touch, 390 px checked; the sports figure is decorative (`aria-hidden`), the cards carry meaning. Body-zone canvas still gated. `scan.test.tsx` |
| `REQ-SCAN-012` | Tobacco/alcohol/substance tracking is optional Health scope, not required Workout input or model context. | Tap-first scan fields; clinical/privacy policy | Consent, isolation and no-advice tests. | blocked |

## Deferred scope

`REQ-SCAN-REL-*` does not exist yet. Relationship scanning, contact import, communication analysis and relationship scoring are excluded until their own vision, privacy and threat-model record is approved.
