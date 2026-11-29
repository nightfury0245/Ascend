# Ascend infrastructure: Alpha → OLE → desktop

**ID:** `OPS-INFRA-001` · **Version:**1.1 · **Decision:** `DEC-INFRA-20261116` plus `REL-PUBLIC-20261116` · **Owner:** project operator · **Reviewed:**2026-11-16, Asia/Kolkata.

This is the canonical map: **Alpha = site hosting**, **OLE = backend/data/small AI**, **ALKETRON_PC = Strata brain**. The new [public `/play/` app](PUBLIC_SIDE_BY_SIDE.md) now implements and validates that path using the existing Cloudflare tunnel/hostname. Original `/` intentionally keeps its old Alpha backend/DB; no legacy cutover/reset is requested. Preserve both data sets and distinguish their URLs.

## 1. Assigned responsibilities

| Machine | Assigned role | Runs/should run here | Boundary |
|---|---|---|---|
| **Alpha**, Ubuntu Linux | Public site host/edge | Existing edge/root site plus new `/play/` frontend forwarding privately to OLE | Preserve original root backend/DB; keep DB/model endpoints off public listeners. |
| **OLE**, Windows laptop | Backend/data and small AI services | FastAPI, authoritative gameplay/auth/quest/reward rules, PostgreSQL, backups, call orchestration, speech and bounded small-model workers | Private services; validate AI proposals through deterministic server rules. No automatic backend/DB migration to the desktop. |
| **ALKETRON_PC**, this Windows desktop | AI brain and development/control workstation | Native Strata/Qwen reasoning, source/build tools, private SSH forwarding and current Alpha cable gateway | No Ascend app/database Docker deployment. Keep Strata private. |

OLE's previously verified hardware is32GB RAM and GTX1650Ti4GB VRAM. The deployed Ascend speech worker uses **CPU** faster-whisper `base.en` int8 and eSpeak NG; the broader4GB GPU decision layer is a future capability, not a verified deployed service. Strata is the operator-described125B Qwen model; observed runtime model ID is `qwen3.8-flash-next-iq3_s`. Treat runtime ID as configuration identity, not independent proof of parameter count.

### Deployed application flow — /play integrated, root preserved

```mermaid
flowchart LR
    User[Browser / mobile client] --> Alpha[Alpha: public HTTPS and website]
    Alpha -->|/play API: private mTLS18443| OLE[OLE: new public backend and data]
    Alpha -->|Original root/API unchanged| Legacy[Preserved Alpha backend and DB]
    OLE --> Small[OLE: small AI / speech workers]
    OLE --> DB[(OLE: PostgreSQL and backups)]
    OLE --> Bridge[OLE loopback 18090: private SSH bridge]
    Bridge --> Brain[Desktop Strata: loopback 8080]
    Brain --> OLE
```

The backend owns accounts, consent, quest lifecycle, grading and reward ledgers. Small models and Strata supply checked proposals/content; neither becomes a second writer of player state. Internet speech currently follows client → backend → OLE speech → desktop reasoning → OLE speech → client, using foreground bounded turns. No telephone provider, autonomous/background ringing or full-duplex capability is implied by this topology.

## 2. Observed deployment — 2026-11-16

Initial read-only audit plus the subsequent side-by-side deployment confirmed:

| Host | Actually running | Evidence/meaning |
|---|---|---|
| Alpha | Preserved `player-system` web/backend/DB/backup, separate File Browser, new `ascend-public-web-1` | Existing8083 nginx forwards root/API locally and only `/play/` to the new frontend over frontend-only Docker network. Existing tunnel routes cloud→8080/ascend→8083/catchall404 unchanged. |
| OLE | Existing main/A/audio plus new `ascend-public` backend/DB/mTLS gateway/backup | New app has independent data/secrets at schema0011. Public signup/CSRF/CV/real Strata selection/speech readiness passed through Alpha→OLE; existing private data retained. |
| Desktop | Strata and private OLE forwards | `/health` returned `service:strata`, `loaded:true`, runtime model ID above. Desktop app forwards18080/18082 returned ready in the preceding network validation. |

**Data boundary:** this was an additive deployment, not a data cutover. Original root uses the retained Alpha stack; `/play/` uses new independent OLE data. Do not delete/merge/reset either, claim old accounts were migrated or automatically retire the legacy backend. [Current release/runbook](PUBLIC_SIDE_BY_SIDE.md) supersedes v1.0's unimplemented-path statements.

Names are different kinds of things:

- **Alpha** is a physical Linux server. **Ascend A** is the active product/version line, currently also available privately on OLE. They are not synonyms.
- **B** is the rejected/archived product experiment. Its backend/DB stay stopped; old B URLs redirect to A. It is not the name of the backend machine.
- OLE also has an existing `player-demo` stack and other projects. Those are not automatically the archived B. Do not use host-wide Docker stop/prune/reset operations or delete volumes based on a similar name.
- Phone apps are clients. Their current developer setup uses ADB/desktop forwarding; it is not independent public/mobile-data connectivity.

## 3. Addresses and ports — always include the host

Addresses below were observed on2026-11-16. Recheck DHCP addresses before changing access rules.

| Host/surface | Address | Purpose / exposure |
|---|---|---|
| Original public site | `https://ascend.tdklab.online/` | Existing tunnel→Alpha8083→legacy local API/data, preserved |
| New public app | `https://ascend.tdklab.online/play/` | Same tunnel/hostname; Alpha path frontend→private OLE backend/data→Strata |
| Alpha wired | `192.168.137.2/30`, eno1, MAC `B4:B6:86:91:E4:38` | Dedicated desktop cable; preferred administration address |
| Alpha Wi-Fi | `192.168.1.2`, wlo1 | Existing LAN access retained; generic traffic may still prefer this interface |
| Alpha SSH | `.137.2:22` | UFW allows only desktop192.168.137.1 on eno1; existing Wi-Fi SSH subnet rule retained |
| Alpha Ascend web | **Alpha** `127.0.0.1:8083` | Existing site origin; `/api/v1/ready` returned `{"status":"ready"}` |
| Alpha new frontend | **Alpha** `127.0.0.1:8084` / `ascend-public-site` on frontend-only edge network | Old nginx proxies `/play/`; new frontend strips path internally before its OLE API hop |
| Alpha File Browser | **Alpha** `:8080` | Separate existing service; do not mistake its HTTP200 HTML for Ascend readiness |
| OLE LAN/admin | `192.168.1.7`, user `Oleve` | Private Windows SSH host; keep existing desktop-source restriction |
| OLE personal/main web | **OLE** `127.0.0.1:8080` | Separate existing personal/main account/database |
| OLE active A web | **OLE** `127.0.0.1:8082` | Active A product/preview, separate A database |
| OLE old B URL | **OLE** `127.0.0.1:8083` | Redirect only; no live B backend/database |
| OLE API / PostgreSQL | Docker-internal8000 /5432 | No public database/API listener; main and A own separate volumes |
| OLE new public API gateway | **OLE** `192.168.1.7:18443` | mTLS client-certificate-required, firewall scoped to Alpha/direct-NAT sources; new backend/DB stay internal |
| OLE speech API | Private container8090 / host loopback18091 | Shared-secret protected; audio is transient, not a public speech endpoint |
| OLE model bridge | **OLE** `127.0.0.1:18090` | Reverse SSH destination forwarding to desktop Strata; backend uses `host.docker.internal:18090/v1` |
| Desktop Wi-Fi | `192.168.1.171`, gateway192.168.1.1 | Desktop's only IPv4 default upstream |
| Desktop cable | `192.168.137.1/30`, Ethernet3 | Gateway/NAT for Alpha; never accept a default gateway from this cable |
| Desktop Strata | **Desktop** `127.0.0.1:8080` | Private reasoning server, `/health`, OpenAI-compatible `/v1` |
| Desktop personal / A views | **Desktop** `127.0.0.1:18080` /`:18082` | SSH local forwards to OLE8080/8082 |
| Desktop old B view | **Desktop** `127.0.0.1:18083` | Forwards OLE's redirect; do not revive B |

`localhost` refers to the machine executing the command. Desktop8080=Strata, OLE8080=main web, Alpha8080=File Browser. Alpha8083=existing site, OLE8083=archived-B redirect. Never substitute these ports without their host context.

## 4. Network and trust paths

```mermaid
flowchart LR
    Router[Router / internet] --> Wifi[Desktop Wi-Fi: sole default route]
    Wifi --> NAT[Desktop NAT 192.168.137.0/30]
    NAT --> Cable[Alpha eno1: 192.168.137.2]
    Desktop[Desktop SSH client] -->|private administration and forwards| OLE[OLE 192.168.1.7]
    Desktop -->|restricted key and sudo| Cable
```

Desktop `Ascend-Alpha-Cable` NAT has zero incoming static mappings. Its persistent neighbor entry binds .137.2 to Alpha's Ethernet MAC. Ethernet DHCP and router discovery are disabled; received default routes are ignored, IPv6 forwarding is disabled. IPv4 forwarding serves the cable. The link is bidirectional for replies; “one way” means the desktop does not adopt Alpha as its upstream router. IP/MAC binding is practical association and can be bypassed by spoofing both; SSH identity is protected separately by keys and known-host verification.

Alpha's `ascend-desktop-cable` NetworkManager profile persists its .137.2/30 address, gateway .137.1, DNS1.1.1.1/9.9.9.9 and explicit routes to those DNS servers. Scoped dispatcher hook `/etc/NetworkManager/dispatcher.d/70-ascend-cable-dns` registers DNS on eno1 after activation. Wired DNS/HTTPS and automatic recovery after connection reactivation passed. Wi-Fi profiles were retained; physical unplug, reboot and actual upstream-outage behavior have not been validated.

**Deployed Alpha→OLE transport:** dedicated internal CA/server/client certificates, verified mTLS on18443 and narrow OLE firewall rule. No new SSH tunnel key, public DB/model port or Cloudflare change. Admin SSH key remains restricted and is not the API transport. Path-scoped cookie names and browser-storage keys avoid accidental root/new-app interference; same-origin paths are not an XSS security boundary. See [TLS rotation, settings and rollback](PUBLIC_SIDE_BY_SIDE.md).

## 5. Access and source locations

### Alpha: key-only operator automation

From this desktop, verify identity and sudo without requiring a terminal:

```powershell
ssh -T -i C:/Users/ALKETRON/.ssh/ascend_alpha_ed25519 -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o HostKeyAlias=192.168.1.2 ascendops@192.168.137.2 "hostname; sudo -n id -u"
```

Expected: `alpha`, then0. Known hosts are in `C:\Users\ALKETRON\.ssh\known_hosts`; the alias preserves the existing Alpha identity when using its cable IP. Key source restrictions allow only desktop192.168.1.171/192.168.137.1. The password-locked `ascendops` account has full noninteractive sudo via `/etc/sudoers.d/90-ascendops`; its key grants administrative authority. Private key has current-user-only Windows ACL and no passphrase for unattended operation. Never print/copy it. Original `admim` login remains unchanged. Detailed rollback/revocation: [cable/access runbook](LINUX_LAN_TESTER_HOST.md).

Existing Alpha source/deployment home is historically `/home/admim/Ascend`; audit the actual checkout/Compose paths before changes. Network snapshots are root-only `/var/backups/ascend-network/`. Do not run an empty checkout against existing production volumes.

### OLE: existing private SSH

```powershell
ssh -i E:/Local_LLM/infrastructure/ssh/laptop_worker_ed25519 -o BatchMode=yes -o PasswordAuthentication=no -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=E:/Local_LLM/infrastructure/ssh/known_hosts Oleve@192.168.1.7
```

Main source/deployment: `C:\Users\Oleve\Ascend`, Compose under `deploy`. Active A uses the retained `ascend-compare` project with separate volumes; see [A consolidation](ASCEND_A_CONSOLIDATION.md). Secrets stay on the host/private archives, not in docs. [OLE runbook](../OLE_OPERATIONS.md) covers backup, test DB and recovery commands.

### Desktop: source and model

Project checkout: `E:\Gigs\Couch\Ascend`; current work branch `feat/core-lanes-v1`, with existing uncommitted work that must be preserved. Model installation: `J:\model\Strata`; supervisor uses `.venv\Scripts\python.exe`, `serve\server.py`, `strata-iq3_s.json`. Weights/installations are not source-code artifacts to copy with a deployment.

Normal-user scheduled task **Ascend Desktop Standby** runs `deploy/desktop/standby.ps1` after sign-in, maintains one model process and the OLE forwards. Check before starting another model:

```powershell
& 'E:\Gigs\Couch\Ascend\deploy\desktop\standby.ps1' -CheckOnly
Invoke-RestMethod http://127.0.0.1:8080/health
```

If a manual model start is actually needed after checking the supervisor, **Command Prompt** uses `"J:\model\Strata\run-iq3_s.bat"`; **PowerShell** uses `& 'J:\model\Strata\run-iq3_s.bat'`. Do not paste PowerShell's `&` form into Command Prompt or launch a second memory-heavy instance.

## 6. Startup, failures and recovery

1. Keep the desktop's Wi-Fi upstream and cable guard intact. Desktop sleep/reboot affects both the model and the cable internet/DNS dependency; Alpha's retained Wi-Fi is not a tested availability fallback.
2. Sign in on OLE and confirm Docker Engine/services are ready. **Ascend OLE Docker Startup** runs after sign-in; no automatic-login password is configured. OLE retains Docker virtualization.
3. Sign in on the desktop, allow Strata to warm, and check the normal-user standby task and actual endpoints. Process existence alone is not readiness. The supervisor waits for memory/headroom and will not replace an unrelated8080 listener.
4. Check OLE→Strata via the private18090 bridge and backend, then audio readiness as needed. A healthy model alone does not verify a usable player response or voice conversation.
5. On Alpha, confirm cable SSH/DNS, edge and both routes: old `/api/v1/ready` versus new `/play/api/v1/ready` through8083. The new route uses OLE; old readiness alone does not validate it. Preserve the frontend-edge network on maintenance/recreation and use the public release's exact project files.

| Failure | Dependency / response |
|---|---|
| Strata or desktop forward down | OLE cannot obtain deep reasoning; honor bounded timeout/fallback policies, never invent a successful model result. |
| OLE down | New public `/play/` API/data/speech and private A/main unavailable. Old root's separate Alpha backend is a different deployment. |
| Alpha down | Public hosting unavailable even if OLE/Strata are healthy. |
| Desktop sleep/Wi-Fi failure | Cable internet path and model/forwards can fail; no guarantee of independent server uptime. |
| DHCP IP changed | Recheck exact host identities and narrow source rules; do not disable firewalls or strict host-key checks. |
| Desktop reboot | Operator deferred it; Hyper-V/VMP/VBS disablement and postboot runtime recovery still require verification. Do not restart or re-enable desktop virtualization to “fix” Docker. |

[Desktop recovery/mitigation](DESKTOP_STANDBY_AND_HYPERVISOR.md) owns the detailed boot procedure. This map does not claim crash prevention, tested reboot recovery or high availability. Temporary setup HTTP8787 and its firewall exception are **closed**; they are not permanent infrastructure.

## 7. Remaining work for the agreed three-machine deployment

**INFRA-001:** Additive release has old-stack baseline/dump and a separate new OLE DB with tested scratch restore. No existing-data merge/cutover is requested. Any later migration still needs its own full legacy-data/release-parity audit; never silently merge/reset.

**INFRA-002: delivered for `/play/`.** Private mTLS API, compatible release, secure scoped cookies/CSRF, upload/stream timeouts, resource bounds and independent OLE DB. Legacy root backend/DB deliberately retained; retirement is not part of this task.

**INFRA-003: initial public smoke delivered.** Signup/CSRF/Home/large CV/Strata-selected practice/worker readiness and test-account cleanup passed with a release ID; first model fallback remains recorded. Physical conversation, native public routing, voice/background/full-duplex and reliability testing remain open. No private demo auto-login is published.

**INFRA-004:** Validate startup/reboot, physical reconnect and upstream outage/recovery at an appropriate time. Decide whether public hosting should use the main router directly rather than depend on desktop sharing. No uptime promise until those dependencies are addressed.

**INFRA-005:** Inventory and bound any additional OLE GPU/small-model services before claiming a generic4GB AI decision layer. Log proposals/validation/model versions and latency; keep backend outcomes deterministic and traceable. No background data capture or broad new phone permissions follow from infrastructure readiness.

## 8. Rules for future agents and documentation updates

- Read this map, [AGENTS.md](../../AGENTS.md), [current to-do](../todo/CURRENT.md) and the host runbook before changes. Preserve the operator's role assignment; do not rehost backend/DB on this desktop.
- Scope Docker actions to the exact reviewed project and Compose file. Preserve Alpha/OLE account data, separate main/A volumes and archived B. `player_test` is the only authorized disposable integration database; never substitute `player`.
- Keep DB, Docker control, Strata and speech endpoints private. Store private keys/tokens/env/backups on their existing private paths; documentation records names/locations, never credential contents.
- Retain metadata-only operational logs: build/request IDs, route, status, timing and validated outcomes. Raw CVs, health notes, passwords, voice recordings/transcripts and real-user model prompts do not belong in infrastructure logs. Synthetic research evidence is separately identified/private.
- When a role, IP/port, route, key restriction, schema, data owner or recovery task changes: update this canonical map, affected host runbooks and `CURRENT.md`, then append a dated entry to [the log](../logs/2026-11.md). Record tested versus proposed behavior and rollback. Do not silently rewrite historical release evidence.

Evidence: v1.0 read-only host inventory followed by [public /play release and validation](PUBLIC_SIDE_BY_SIDE.md); [network/access](LINUX_LAN_TESTER_HOST.md); [OLE operations](../OLE_OPERATIONS.md); [A/B consolidation](ASCEND_A_CONSOLIDATION.md); [internet calling](../implementation/INTERNET_CALLING_2026-11-15.md); [phone limits](../implementation/PHONE_VOICE_TEST_2026-11-15.md). v1.1 records actual deployment changes; earlier no-deployment claims describe only the initial documentation pass.
