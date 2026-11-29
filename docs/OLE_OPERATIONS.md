# OLE Operations Runbook

**Public deployment,2026-11-16:** [side-by-side /play runbook](operations/PUBLIC_SIDE_BY_SIDE.md) and [host map](operations/INFRASTRUCTURE.md). OLE now runs independent `ascend-public` backend/DB/backup plus mTLS API gateway18443 for Alpha's `/play/` frontend. Exact Compose/secrets/backups live at `C:\Users\Oleve\AscendPublic`; existing main/A/demo and unrelated projects remain. Alpha root site still owns its separate legacy data. Never confuse the new public project/volume with the existing stacks.

**Latest voice route (2026-11-15):** [internet calling / schema0011](implementation/INTERNET_CALLING_2026-11-15.md). Audio service and DB/app on OLE, Strata on desktop. Twilio setup canceled; PSTN worker stopped/restart=no, `retired-pstn` profile. Audio API is private/internal, loopback18091 for A, authenticated by a separate private secret. No new LAN/public endpoint. Older provider requirements below are historical PSTN requirements.

**Current:** [A consolidation/B archive](operations/ASCEND_A_CONSOLIDATION.md), 2026-11-15. Active A8082, old B8083 redirects to A. B's three containers stopped/restart=no, archived profile. A original player/quest preserved at schema0010; personal frontend same feature line, separate DB. Do not run retired initializer. Provider signup/verification still pending; no OTP/call claimed.

**Earlier release, before consolidation (2026-11-15):** [Daily five](implementation/DAILY_FIVE_2026-11-15.md) then on main/B schema 0010, 291 backend/39 frontend tests and restore-copy/live checks. No new main account or reset. CV proxy limit is 3m for base64 JSON; backend raw file cap stays 2 MB. Current A release adds the Home-loop fixes and 43 frontend tests. Existing provider-disabled and deferred-desktop-reboot boundaries remain.

**Current override, 2026-11-14:** [signup/phone release](implementation/SIGNUP_PHONE_RETEST_2026-11-14.md), schema **0009** on main and comparison B. Operator explicitly authorized a backed-up main-account reset for fresh signup; it completed with zero players/account-owned rows immediately afterward. Do not repeat that reset. Registration is open on private main; same email preserves the private pilot binding, but explicit phone linking/consent/provider verification remain separate. A stays historical; Alpha untouched. Backup and evidence are linked in that release.

OLE is the private Windows laptop used for the Couch Life Docker stack and future bounded local-AI worker experiments. It is not a public server and does not expose Postgres, the API, Strata, or Docker to the internet.

## Current role and boundaries

Standby/reboot recovery: [desktop hypervisor mitigation and host startup](operations/DESKTOP_STANDBY_AND_HYPERVISOR.md). OLE retains virtualization for Docker. Its `Ascend OLE Docker Startup` task starts/checks Docker after Oleve signs in; no automatic login was configured. Desktop Strata and SSH recovery use a separate normal-user logon supervisor.

Active A preview: [consolidation runbook](operations/ASCEND_A_CONSOLIDATION.md). The retained `ascend-compare` project hosts A and its separate synthetic data; B is archived. The [old comparison runbook](operations/OLE_COMPARISON.md) is historical and must not be used to revive B.

| Component | Location | Boundary |
|---|---|---|
| Couch Life Docker stack | `C:\Users\Oleve\Ascend\deploy` on OLE | web is bound to OLE loopback only; database and API are Docker-internal |
| Strata 125B model | desktop | loopback-only; OLE backend uses the private reverse SSH bridge on port 18090 |
| SSH administration | desktop → OLE | key-only, LAN-only, firewall restricted to the desktop’s current private IP |
| Future small AI decisions | OLE | candidate output only; validated by deterministic desktop/server rules |

OLE was verified as a 32 GB RAM, i7-10870H, GTX 1650 Ti (4 GB) machine. It has enough headroom for Docker/Postgres and narrow local models, but it is not the host for the 125B Strata model.

## Private SSH connection

The stable OLE address is currently `192.168.1.7`, account `Oleve`. The desktop’s address can change with DHCP, so check it before assuming the SSH firewall is correct:

```powershell
Get-NetIPAddress -AddressFamily IPv4 |
  Where-Object {$_.IPAddress -like '192.168.1.*'} |
  Select-Object InterfaceAlias,IPAddress
```

From the desktop, use the saved key and known-hosts file:

```powershell
ssh -i E:\Local_LLM\infrastructure\ssh\laptop_worker_ed25519 `
  -o BatchMode=yes `
  -o PasswordAuthentication=no `
  -o KbdInteractiveAuthentication=no `
  -o IdentitiesOnly=yes `
  -o StrictHostKeyChecking=yes `
  -o UserKnownHostsFile=E:\Local_LLM\infrastructure\ssh\known_hosts `
  Oleve@192.168.1.7
```

If port 22 is unavailable after the desktop receives a new LAN IP, update **only** OLE’s existing restricted rule from an elevated OLE session:

```powershell
Set-NetFirewallRule -DisplayName 'LocalLLM-SSH-Desktop-Only' -RemoteAddress <desktop-private-ip>
```

Never create a router port forward, public SSH rule, password login, cloud relay, or broad `0.0.0.0/0` allow rule.

## Docker stack

The source currently deployed to OLE lives at `C:\Users\Oleve\Ascend`. Deployment secrets are in `C:\Users\Oleve\Ascend\deploy\.env`; never copy or commit this file.

Services:

| Service | Exposure |
|---|---|
| `db` | Docker internal network only |
| `backend` | Docker internal network only |
| `web` | `127.0.0.1:8080` on OLE only |
| `backup` | Docker internal network; verified daily dumps under `deploy\backups` |
| `voice_worker` | Docker internal network; durable operator call outbox, 192 MB memory cap; live dialing disabled |

Read-only health checks from an OLE shell:

```powershell
Set-Location C:\Users\Oleve\Ascend\deploy
docker compose ps
Invoke-RestMethod http://127.0.0.1:8080/api/v1/ready
docker compose logs --tail 100 backend
```

Run a verified backup:

```powershell
Set-Location C:\Users\Oleve\Ascend\deploy
docker compose exec backup /backup.sh
```

For a desktop-only browser session, create a localhost SSH tunnel and open `http://127.0.0.1:18080` on the desktop:

```powershell
ssh -N -L 127.0.0.1:18080:127.0.0.1:8080 `
  -i E:\Local_LLM\infrastructure\ssh\laptop_worker_ed25519 `
  -o BatchMode=yes -o IdentitiesOnly=yes `
  -o StrictHostKeyChecking=yes `
  -o UserKnownHostsFile=E:\Local_LLM\infrastructure\ssh\known_hosts `
  Oleve@192.168.1.7
```

Docker Desktop can require an active interactive OLE session for image pulls because its Windows credential helper is tied to that session. Do not delete or rewrite the user’s Docker credential configuration to work around this. If a pull fails with a missing logon-session error, unlock OLE and run the update through its interactive session.

### Current deployment safety note

The private OLE deployment uses `COOKIE_SECURE=false` because its web server is loopback-only HTTP and reached via an SSH tunnel. Before any HTTPS/public tunnel deployment, set `COOKIE_SECURE=true`, use a real TLS terminator, review CORS/host settings, and run a fresh security review.

## Strata bridge (enabled 2026-11-10, reverse SSH tunnel)

Strata stays bound to `127.0.0.1:8080` on the desktop. The desktop opens a reverse tunnel over the existing key-only SSH connection, so Strata appears on **OLE loopback only** at `127.0.0.1:18090`. No firewall rule, LAN listener or port forward is involved.

```powershell
ssh -N -R 127.0.0.1:18090:127.0.0.1:8080 `
  -i E:\Local_LLM\infrastructure\ssh\laptop_worker_ed25519 `
  -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes `
  -o UserKnownHostsFile=E:\Local_LLM\infrastructure\ssh\known_hosts `
  -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 Oleve@192.168.1.7
```

OLE's `deploy\.env` sets `AI_ENABLED=true`, `AI_BASE_URL=http://host.docker.internal:18090/v1` and `AI_MODEL=qwen3.8-flash-next-iq3_s`. The previous file is kept as `deploy\.env.bak-pre-strata`.

- The tunnel lives only while that desktop `ssh` process runs. When it's down, the app falls back to its deterministic rules.
- Strata's config (`J:\model\Strata\strata-iq3_s.json`) lists `host.docker.internal` in `allowed_hosts`, so its DNS-rebinding guard accepts the backend. Strata has no API key yet: any process on OLE can use the tunnel. Setting `api_key` (and `AI_API_KEY` on OLE) closes that.
- The current managed SSH session has keepalives and forwards desktop browser port 18080 plus OLE model port 18090. It is not a permanent Windows service; sleep, Wi-Fi drops or ending the session interrupt it. Reopen the documented tunnel when needed.
- The model is still only a proposal engine. Deterministic validation and fallback stay active.

## Verified OLE release — 2026-11-14

**Superseded later the same day:** current schema is `0008`; see [unified behavior-design release/evidence](research/BEHAVIOR_DESIGN_UNIFIED.md). This section retains the earlier calling baseline/recovery record. Current full backend suite is 272 tests, frontend 33; all five services run on OLE. No provider or live calling was enabled.

Latest pre-update backup: `deploy\backups\ascend-before-behavior-20261114.dump`, SHA256 `A7D5B4FBBECF7BF804A0FCBB4C1263990657159C8E66E00C415D4228C6FBEC7B`. Source archive: `C:\Users\Oleve\Ascend-before-behavior-20261114.tar`. Restore-check database `player_behavior_restorecheck` upgraded 0007→0008 with the original one player/quest; live counts remain the same. Logs are under `deploy\behavior-evidence`. `ole-build-test.ps1 -EvidenceDirectory behavior-evidence` keeps this release's evidence separate from the calling baseline. Saved plans block 0008 downgrade to prevent silent loss. Temporary interactive build tasks were removed after completion.

See [calling implementation and evidence](implementation/CALLING_PILOT_2026-11-14.md) and [release record](versions/OLE_VOICE_PILOT_2026-11-14.md). All five services are running; web/backend/db are healthy. PostgreSQL is revision `0007`; its existing one player and one quest were preserved. A read-only schema comparison found no missing ORM tables/columns, and the existing player's Status loaded five radar lanes (transaction rolled back).

The desktop app preview on port 8012 was retired and its Docker daemon is stopped. Do not recreate a desktop database stack. The desktop's Strata on port 8080 is intentional. Browser access to OLE is [http://127.0.0.1:18080](http://127.0.0.1:18080) while the forward is alive.

Recovery files on OLE:

- `deploy\backups\ascend-before-voice-20261114.dump`: custom-format PostgreSQL dump, SHA256 `1733C712C8B5EA50E8ECAF69B8E7525659BF5405C40DF2C769A4FFDB4146A696`.
- `C:\Users\Oleve\Ascend-before-voice-20261114.tar`: source snapshot, kept on OLE. No cached prior-image rollback tag was available.
- The dump was restored into `player_voice_restorecheck` and upgraded successfully from `0005` to `0007`, retaining one player/quest. This is a separate database, not the live database.

OLE's older `0005` lacks the new rollback archive. Do not rerun it or blindly downgrade. Prefer a forward fix; restoring the backup loses later activity and requires stopping writers, preserving a fresh dump and verifying the intended database/volume first. Never use `docker compose down -v` as an update step.

`deploy\ole-build-test.ps1` builds the app and test images in OLE's signed-in session. It runs the full backend suite against **only** `player_test`, stripping live AI/voice configuration from the test process. Latest result: 265 passed, one dependency deprecation warning. Evidence is under `deploy\voice-evidence`. The temporary interactive build task was removed after success; it is not a resident service.

The calling pilot has no provider credentials, live dialing is disabled, destination verification is false and calling consent remains off. Only the masked destination is exposed. Do not turn on live calling merely to clear a readiness warning. The worker and preview do not award XP. The source-level activation correction command was not run in this deployment; that separate data operation remains tracked.

## OLE as an AI decision worker

OLE’s 4 GB GPU is for bounded local jobs, not a second authority. Suitable future uses include queued text classification, schema-constrained candidate generation, local video-frame feature extraction, and connector-summary review. Every job must have a clear input schema, resource cap, provenance record, deterministic validator, timeout, and safe fallback.

Unsuitable uses include silent contact/message scanning, autonomous reward issuance, permission decisions, financial advice, medical judgment, raw-video upload, or any change to player state without a deterministic server rule.
