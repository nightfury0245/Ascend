# Calling pilot traceability

**ID:** `TRACE-VOICE-001` · **Reviewed:** 2026-11-14. Authority: operator requested user calling and OLE-only app/database hosting, then chose integration preparation without a provider.

| Requirement | Implementation | Evidence / state |
| --- | --- | --- |
| `REQ-VOICE-001`: OLE owns app, database and voice worker; desktop owns Strata | `deploy/docker-compose.yml`, `AGENTS.md`, OLE runbook | Five OLE services running; desktop preview retired; [release](../versions/OLE_VOICE_PILOT_2026-11-14.md) |
| `REQ-VOICE-002`: explicit calling consent and operator-only destination | `services/voice.py`, `api/v1/voice.py`, `components/Calling.tsx` | `test_voice_api.py`, `calling.test.tsx`; deployed preview, consent unchanged/off |
| `REQ-VOICE-003`: deterministic quiet time, burden and no duplicate redial | `domain/voice.py`, `services/voice_worker.py`, migration `0007` | Unit/API tests cover one daily attempt, active uniqueness, timeout ambiguity, idempotency and revocation |
| `REQ-VOICE-004`: no XP, recording or arbitrary target entry | Fixed script/TwiML, masked audit, extra API fields forbidden | Mock transport tests; OLE preview made zero provider requests and no ledger change |
| `REQ-VOICE-005`: preserve account/data across rollout | Separate restored-copy migration, persistent volume, backup | Existing one player/quest retained; metadata and Status smoke checks |
| `REQ-VOICE-006`: use desktop Strata for deeper work without dialing authority | Private SSH reverse forwarding | Two synthetic raw bridge responses; proposal only |
| `REQ-VOICE-007`: conversational audio and adaptive calling | Future DTMF/STT/TTS, channel/availability gates | Pending; no provider, no real call, no scheduled calls or conversation implemented |

[Implementation and provider references](../implementation/CALLING_PILOT_2026-11-14.md) · [raw evidence](../../output/voice-pilot/2026-11-14/README.md). Transport mocks and synthetic timing are not evidence of real-user benefit.
