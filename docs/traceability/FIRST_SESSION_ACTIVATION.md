# First session activation traceability

**Trace ID:** `VISION-FIRST-SESSION`  
**Status:** draft; documentation only; 2026-11-10

| ID | Requirement | Authoritative record | Current evidence | Required future proof | Status |
|---|---|---|---|---|---|
| `REQ-UX-001` | A new player sees one obvious primary action after setup. | [First session activation](../vision/FIRST_SESSION_ACTIVATION.md) | Current status dashboard has a clickable quest row but no activation CTA. | Usability session + CTA impression/activation evidence. | draft |
| `REQ-UX-002` | The primary mission shows lane link, effort, valid completion, fallback and next unlock before it begins. | First session activation | Current quest flow contains details after opening; the landing does not teach this path. | Acceptance/e2e/accessibility tests. | draft |
| `REQ-UX-003` | The pentagon explains selected focus lanes and connects the current mission to one lane. | First session activation | Current radar shows five lanes without first-session instruction. | First-session comprehension test. | draft |
| `REQ-UX-004` | Level 2 requires one policy-accepted real micro-quest, not setup clicks. | First session activation; `DATA-CLV1-003` | No explicit first-level campaign exists. | Reward-policy tests and ledger receipt. | blocked |
| `REQ-UX-005` | Player can change lane, defer or exit without a penalty. | First session activation; PRODUCT_VISION | Existing quest flow has skip/move controls, not an activation-specific route. | Lifecycle/e2e tests. | draft |
| `REQ-DATA-UX-001` | Every activation transition has a privacy-bounded, deterministic event record. | [Interaction telemetry contract](../data/INTERACTION_TELEMETRY_CONTRACT.md) | Current planning/sync events cannot represent UI interaction semantics. | Schema/API/event-validator/rollup tests. | draft |
| `REQ-DATA-UX-002` | Analytics distinguishes impressions, CTA activation, quest start, outcome and receipt. | Interaction telemetry contract | No dedicated interaction taxonomy exists. | Event contract test suite and audit export. | draft |

## Dependency order

1. Approve the first-session journey and reward boundary.
2. Approve `DATA-UX-001` privacy, retention and event catalogue.
3. Specify the starter micro-quest and XP/coin policy under `DATA-CLV1-003`.
4. Build and test the activation rail plus deterministic telemetry.
5. Run a controlled first-session study; update the design from evidence.
