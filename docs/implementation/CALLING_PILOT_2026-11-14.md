# Calling pilot and OLE hosting

**Record:** `IMPL-VOICE-001` · **Date:** 2026-11-14, Asia/Kolkata  
**Authority:** the operator requested Ascend calling, required app/database hosting on OLE, supplied a test destination, and selected “No provider yet—prepare the integration.” No provider account or paid call was created.

## Host responsibilities

Later operational recovery: [standby and desktop mitigation](../operations/DESKTOP_STANDBY_AND_HYPERVISOR.md). Strata/SSH are restored and OLE startup recovery is registered. This does not add a provider, consent, STT, scheduled calls or continuous conversation; live dialing remains disabled.

| Host | Responsibility |
| --- | --- |
| OLE, `192.168.1.7` | Persistent PostgreSQL 16, FastAPI, nginx, backup service, durable call worker and audio experiments. |
| Desktop | Strata's existing IQ3_S model, source editing and the private SSH bridge/browser forwarding. No running app/database deployment belongs here. |
| Future calling provider | PSTN connectivity. The implemented first adapter uses Twilio's REST API; a provider account, usable caller ID, verified destination and outbound permission are still needed. |

OLE's observed hardware: about 32 GB RAM, GTX 1650 Ti with 4 GB VRAM. About 1.5 GB GPU memory was free during inspection, so this is not a claim that 4 GB is available to a voice model. The first rehearsal uses Windows speech synthesis on OLE's CPU; it adds no GPU model.

## Implemented first cycle

1. **Preview:** Player → Calling shows the exact neutral script and stores a preview occurrence. No network call is made.
2. **Consent:** one settings checkbox allows requested tests. It does not place a call or enroll anyone in recurring calls.
3. **Manual request:** the only live destination is the configured operator's number, stored in OLE's private environment file. Clients cannot supply a destination. Caller account, provider credentials and provider verification must be configured, live calling must be enabled, and the operator must have opted in.
4. **Eligibility:** one dispatch attempt per local day, 09:00–21:00 in the account timezone, and no active/uncertain call. Worker rechecks eligibility before dispatch.
5. **Durable claim:** the worker commits `submitting` before making the provider request. It never automatically redials an ambiguous timeout or a crash after claiming. Unknown dispatches need provider reconciliation.
6. **Phone test:** inline TwiML identifies Ascend as an AI assistant, explains that it is a requested connection test, and hangs up. Ring timeout is 20 seconds; connected audio is capped at 45 seconds. There is no recording, speech capture, webhook/public ingress requirement or private quest content in this milestone.
7. **Outcome:** the worker polls provider call status. Completed means the call transport finished, not that a human listened or completed a quest. No call/preview awards XP, coins, skills or quest evidence.

Revoking consent cancels jobs still waiting to dispatch. It cannot recall a request already sent to the provider. The UI reports that boundary. A canceled/failed/no-answer call is not a failure of the person and creates no game penalty.

## Data and APIs

Migration `0007` creates `voice_preferences` and `voice_calls`. The call record contains a keyed destination hash, last four digits, fixed script/version, transport status, provider call ID and bounded transition events. It does not store a raw phone number, credentials, recording or conversation transcript. Account export/deletion follows existing ownership/cascade rules.

Owner-scoped APIs:

- `GET/PATCH /api/v1/voice/settings`
- `GET/POST /api/v1/voice/calls` (`Idempotency-Key` required for POST; mode `preview` or `live`)
- `POST /api/v1/voice/calls/{id}/cancel` for an undispatched request

Public endpoints and inbound phone handling have not been enabled. The calling worker has a 192 MB container limit and shares the existing internal database network. Its outbox, not Strata, controls dialing.

## Strata and later conversation

Keep Strata on desktop loopback. The existing reverse SSH tunnel exposes it only on OLE loopback `:18090`, consumed by the backend via `host.docker.internal`. No public model or database port is needed.

The first connection test deliberately does not wait on a 125B reasoning call. Ascend's existing Career planning can use Strata separately. A future conversation should acknowledge locally, transcribe with a measured small/CPU model, escalate complex planning to Strata with a deadline, validate its proposal, then synthesize speech. Do not imply that this live conversational path is already implemented.

Next milestones, in order:

1. Connect a provider and validate one manual, consented call to the configured test destination.
2. Add readiness input (DTMF first), snooze/stop behavior, signed callback ingress and explicit result mapping. Never auto-clear a quest from a phone response.
3. Benchmark a small STT/TTS path on OLE, including first-audio latency, background GPU contention, interruption and fallback. Add conversation only after the audio loop is reliable.
4. Add opted-in, availability-aware calling decisions. JITAI can propose a channel; deterministic consent, quiet time, burden and dialing gates remain authoritative. Missing availability data must not become permission to interrupt.

## Provider research and limits

Twilio supports outbound calls with inline TwiML, so this first test can operate without exposing OLE's API publicly. See [Call resource](https://www.twilio.com/docs/voice/api/call-resource). Its current [India voice guidelines](https://www.twilio.com/en-us/guidelines/in/voice) state that outbound calls to India originate from international non-Indian numbers and warn that high volumes of short calls can be blocked. The target number and account restrictions still need real provider verification; API mocks are not proof of carrier delivery.

For later interaction, inline-TwiML Gather actions need absolute callback URLs; see [Gather](https://www.twilio.com/docs/voice/twiml/gather). Validate provider signatures before trusting callbacks; see [webhook security](https://www.twilio.com/docs/usage/security). No callback tunnel is created in this stage.

[faster-whisper](https://github.com/SYSTRAN/faster-whisper) supports CPU/int8 and GPU paths, but its published benchmarks do not establish performance on this laptop. Measure on OLE before selecting a model. No speech model or provider subscription was installed just to claim the future architecture exists.

## Deployment recovery

OLE's prior source and database were backed up before source replacement. The observed database was already revision `0005`, with one player and one quest. Its older `0005` has no Career rollback archive. The new migration does not rerun that history; automatic downgrade refuses that legacy baseline. Use a verified backup restore or a forward fix.

Docker's Windows credential helper requires the interactive OLE logon session. `deploy/ole-build-test.ps1` builds and runs tests in a temporary same-user interactive task, without rewriting the user's Docker credential configuration. Tests use only the separate `player_test` database. Check `deploy/voice-evidence/build-and-tests-result.json` and its log before deploying.

The desktop preview was stopped; the desktop Docker engine was already stopped when migration was attempted. Its disposable test database could not be dumped and is not imported over OLE's existing account. Archived synthetic test transcripts remain in the repository. Preserve OLE's persistent volume; never replace it with the desktop's test schema.

The private test phone number is intentionally omitted from this document. Only its configured last four digits appear in the app. No phone call has been placed while the provider is absent.

## Validated and deployed — 2026-11-14

- OLE: backend, web, PostgreSQL, backup and voice worker running; web/backend/db healthy. Live database `0007`, one original player and one original quest. No password resets or new accounts. Schema comparison found no missing model tables/columns; existing-player Status returned five radar lanes in a rolled-back transaction.
- Backup restored and migrated on separate `player_voice_restorecheck` before live rollout. Recovery paths/checksum are in [OLE operations](../OLE_OPERATIONS.md). OLE source is a snapshot, not a Git checkout; branch remains `feat/core-lanes-v1`, uncommitted. Alpha untouched.
- Full backend suite on OLE `player_test`: **265 passed**, one dependency warning; frontend **30 passed** and production build passed. Provider success/status polling, retries, timeout ambiguity and consent revocation use mocked provider transport, not real carrier delivery. Test subprocesses explicitly clear live AI/voice environment values.
- Existing operator preview persisted once with `preview_no_network`; provider requests **0**, XP ledger unchanged, consent unchanged/off. Live flag and destination verification remain false, provider absent. No scheduled calls or recording enabled.
- Exact synthetic Strata inputs/outputs: fast **4.846 s**, reasoning enabled **9.057 s**; both JSON responses passed only the basic two-minute budget check. Two samples do not establish tail latency, clinical usefulness or task correctness. One output assumed a private-notes section; it is not evidence that such an app feature exists. These proposals were not spoken/executed.
- OLE CPU speech rehearsal: Microsoft David Desktop, **19.09 s**, mono 22050 Hz. It renders the fixed connection script; it is neither an actual call nor a benchmark of future STT/interactive speech.
- Evidence: [artifact index](../../output/voice-pilot/2026-11-14/README.md), [release](../versions/OLE_VOICE_PILOT_2026-11-14.md), [trace](../traceability/VOICE_PILOT.md), `LOG-2026-11-14-005`.

The temporary build task was removed. OLE stays running; the managed SSH session currently serves browser port 18080 and model bridge 18090. A provider account/caller ID and real transport test remain the next external dependency. No automatic calling schedule or live conversational loop is claimed.
