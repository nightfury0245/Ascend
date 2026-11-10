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

## Future Strata bridge (not enabled)

Strata currently listens only on `127.0.0.1:8080` on the desktop. Do not expose it broadly to connect OLE.

Before enabling Couch Life AI from OLE:

1. Generate a high-entropy Strata API key and store it only in Strata’s run configuration and OLE’s deployment `.env`.
2. Restart Strata with a LAN listener only after the key exists.
3. Add a desktop firewall rule that permits TCP 8080 **only** from OLE’s private IP (`192.168.1.7`).
4. Set OLE’s `AI_BASE_URL` to the desktop private address, enable the AI gateway, then restart only the backend.
5. Verify an authenticated request from OLE and confirm unauthenticated requests are rejected.
6. Keep the existing deterministic validation and fallback active; the model must remain a proposal engine.

This is an operational change with model downtime and a security impact. It requires an explicit go-ahead before changing the Strata listener or desktop firewall.

## OLE as an AI decision worker

OLE’s 4 GB GPU is for bounded local jobs, not a second authority. Suitable future uses include queued text classification, schema-constrained candidate generation, local video-frame feature extraction, and connector-summary review. Every job must have a clear input schema, resource cap, provenance record, deterministic validator, timeout, and safe fallback.

Unsuitable uses include silent contact/message scanning, autonomous reward issuance, permission decisions, financial advice, medical judgment, raw-video upload, or any change to player state without a deterministic server rule.
