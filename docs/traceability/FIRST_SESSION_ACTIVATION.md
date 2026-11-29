# First session activation traceability

**Trace ID:** `VISION-FIRST-SESSION`
**Status:** draft; documentation only; 2026-11-10

| ID | Requirement | Authoritative record | Current evidence | Required future proof | Status |
|---|---|---|---|---|---|
| `REQ-UX-001` | A new player sees one obvious primary action after setup. | [First session activation](../vision/FIRST_SESSION_ACTIVATION.md) | Radar home with one scan card; empty Today and duplicate identity hidden during first scan entry. | Owner usability acceptance remains pending. | implemented locally, not deployed (2026-11-14): `status.test.tsx`, `activation.test.tsx`, desktop/mobile browser checks |
| `REQ-UX-002` | The primary mission shows lane link, effort, valid completion, fallback and next unlock before it begins. | First session activation | Current quest flow contains details after opening; the landing does not teach this path. | Acceptance/e2e/accessibility tests. | implemented on branch (OLE): mission card facts; `test_first_session_journey` |
| `REQ-UX-003` | The pentagon explains selected focus lanes and connects the current mission to one lane. | First session activation | Current radar shows five lanes without first-session instruction. | First-session comprehension test. | implemented on branch (OLE): radar highlight and lane note |
| `REQ-UX-004` | Level 2 requires one policy-accepted real micro-quest, not setup clicks. | [First-clear reward policy](../data/FIRST_CLEAR_REWARD_POLICY.md); `DATA-CLV1-003-A` | Fully cleared assigned activation mission with a start, minimum logged minutes and evidence receives a once-per-player XP bridge to Level 2. Setup is excluded and retired templates cannot complete. | Target deployment, ledger correction and owner acceptance. | implemented locally, not deployed (2026-11-14): valid/partial/not-cleared/under-minimum/replay integration tests passed; full loot/economy contract remains open |
| `REQ-UX-005` | Player can change lane, defer or exit without a penalty. | First session activation; PRODUCT_VISION | Existing quest flow has skip/move controls, not an activation-specific route. | Lifecycle/e2e tests. | implemented on branch (OLE): alternatives, quest Skip/Move, `activation.exited`; `test_exit_without_penalty...` |
| `REQ-DATA-UX-001` | Every activation transition has a privacy-bounded, deterministic event record. | [Interaction telemetry contract](../data/INTERACTION_TELEMETRY_CONTRACT.md) | Current planning/sync events cannot represent UI interaction semantics. | Schema/API/event-validator/rollup tests. | implemented on branch (OLE): `interaction_events` and stage machine; `test_activation.py`, `test_activation_api.py` |
| `REQ-DATA-UX-003` | Setup and planning are recorded apart from quest attempts, so analytics cannot read clicks as engagement. | [Telemetry contract](../data/INTERACTION_TELEMETRY_CONTRACT.md#setup-is-not-engagement-implemented-2026-11-11) | `event_class` on every event; server-recorded `setup.*`. | Event-class and forgery tests. | implemented on branch (not deployed): `test_setup_started_or_abandoned_or_completed_earns_nothing`, `test_clients_cannot_forge_server_setup_events` |
| `REQ-DATA-UX-002` | Analytics distinguishes impressions, CTA activation, quest start, outcome and receipt. | Interaction telemetry contract | No dedicated interaction taxonomy exists. | Event contract test suite and audit export. | implemented on branch (OLE): separate impression, CTA, start, outcome and receipt events |

## Dependency order

1. Approve the first-session journey and reward boundary.
2. Approve `DATA-UX-001` privacy, retention and event catalogue.
3. Specify the starter micro-quest and XP/coin policy under `DATA-CLV1-003`.
4. Build and test the activation rail plus deterministic telemetry.
5. Run a controlled first-session study; update the design from evidence.
