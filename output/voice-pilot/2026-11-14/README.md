# OLE calling pilot evidence — 2026-11-14

App, persistent database and calling worker run on OLE. Desktop runs Strata and private SSH forwarding. No actual phone call was placed. Provider credentials are absent; live dialing and destination verification remain disabled and calling consent remains off.

| Artifact | What it proves |
| --- | --- |
| [build-and-tests.log](build-and-tests.log) | OLE image builds and full backend suite: 265 passed, one dependency warning; separate `player_test` database |
| [voice-preflight.json](voice-preflight.json) | Existing operator's preview audit, masked destination, zero provider requests, no XP ledger or consent change |
| [voice-bridge-probe.json](voice-bridge-probe.json) | Exact synthetic inputs and full raw Strata responses from inside OLE: fast 4.846 s, reasoning 9.057 s |
| [ole-connection-test.wav](ole-connection-test.wav) | OLE CPU speech rehearsal of fixed script, Microsoft David Desktop, mono 22050 Hz, 19.09 s |
| [source-manifest.json](source-manifest.json) | SHA256 of the calling/config/deployment files in this uncommitted source snapshot; not a substitute for a release commit |

Both model responses fit the simple two-minute budget check. This is two requests, not a latency distribution or human-outcome study. The fast response assumed an in-app private-notes section; output was not executed or spoken and does not prove that feature exists. No model output can authorize a call or reward.

OLE hosts the originals under `C:\Users\Oleve\Ascend\deploy\voice-evidence`. The audio is a rehearsal, not carrier playback. No phone numbers, provider credentials, recordings or real-user prompt data belong in this directory. Frontend verification: 30 tests and production build passed.

[Implementation](../../../docs/implementation/CALLING_PILOT_2026-11-14.md) · [release/recovery](../../../docs/versions/OLE_VOICE_PILOT_2026-11-14.md) · [backlog](../../../docs/todo/CURRENT.md).
