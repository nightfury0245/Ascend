# OLE Operations Runbook

OLE is the private Windows laptop used for the Couch Life Docker stack and future bounded local-AI worker experiments. It is not a public server and does not expose Postgres, the API, Strata, or Docker to the internet.

## Current role and boundaries

| Component | Location | Boundary |
|---|---|---|
| Couch Life Docker stack | `C:\Users\Oleve\Ascend\deploy` on OLE | web is bound to OLE loopback only; database and API are Docker-internal |
| Strata 125B model | desktop | currently loopback-only; not reachable from OLE until a separate secured bridge is approved |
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
- Strata's DNS-rebinding guard rejects the backend's `host.docker.internal` Host header until that name is in Strata's `allowed_hosts`, or until Strata has an API key. An API key is the stronger option: without one, any process on OLE can use the tunnel.
- The model is still only a proposal engine. Deterministic validation and fallback stay active.

## OLE as an AI decision worker

OLE’s 4 GB GPU is for bounded local jobs, not a second authority. Suitable future uses include queued text classification, schema-constrained candidate generation, local video-frame feature extraction, and connector-summary review. Every job must have a clear input schema, resource cap, provenance record, deterministic validator, timeout, and safe fallback.

Unsuitable uses include silent contact/message scanning, autonomous reward issuance, permission decisions, financial advice, medical judgment, raw-video upload, or any change to player state without a deterministic server rule.
