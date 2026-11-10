# Production Host Record — Alpha

This document separates the live production host from OLE. OLE is the private Docker/test host; **Alpha** is the currently identified production machine.

## Observed from the operator login transcript

| Field | Observed value | Status |
|---|---|---|
| Hostname | `alpha` | operator-provided, 10 Nov 2026 |
| OS | Ubuntu 26.04 LTS | operator-provided |
| Kernel | `7.0.0-30-generic` | operator-provided |
| Private IPv4 | `192.168.1.2` on `wlo1` | operator-provided; TCP/22 reachable from the desktop |
| SSH account | `admim` | operator-provided; password auth currently required |
| Home deployment directory | `~/Ascend` | operator-provided |
| Disk | 97.87 GB root volume, 15.2% used | operator-provided |
| Memory | 36% used; swap 1% used | operator-provided |
| Temperature | 41 °C | operator-provided |
| OS maintenance | 157 updates pending, including 13 standard security updates; reboot required | operator-provided |
| Process health | one zombie process reported | operator-provided |

The home directory also contains `ascend-build.log` and `ascend-deploy.log`. Their contents have not been inspected.

## Access boundary

The desktop can reach Alpha’s SSH service, but this workspace has no production SSH key. A non-interactive key-only check was refused, as expected, with `Permission denied (publickey,password)`.

Do not paste an SSH password into this project, chat, `.env`, script, or document. The correct durable path is a dedicated, passphrase-protected deployment key with a host entry and restricted privileges. Until that exists, use an interactive terminal on the desktop or provide the output of the read-only audit below.

## What is still unknown

The login banner alone does **not** establish that production is running the branch, image, database schema, backups, or AI configuration we expect. These facts remain unverified:

- the current Git commit, branch, and uncommitted changes in `~/Ascend`;
- whether Compose services are running and healthy;
- the exposed hostname, TLS terminator, Cloudflare tunnel/reverse proxy, and firewall scope;
- the active database volume, migration revision, backup location, retention, and restore test;
- whether Strata/AI is enabled, which endpoint it uses, and whether it is authenticated;
- the content of `ascend-build.log` and `ascend-deploy.log`;
- what owns the zombie process;
- monitoring, alerting, log rotation, and post-reboot recovery.

## Read-only production audit

Run this on Alpha from `~/Ascend` and paste the output. It does not change deployment state, install updates, restart services, or reveal secrets:

```bash
set -eu
printf '== git ==\n'
git rev-parse --short HEAD
git branch --show-current
git status --short

printf '\n== compose ==\n'
docker compose ps

printf '\n== application readiness ==\n'
curl -fsS http://127.0.0.1:8080/api/v1/ready || true

printf '\n== last deployment lines ==\n'
tail -n 80 ~/ascend-deploy.log 2>/dev/null || true

printf '\n== recent backup files ==\n'
find ./deploy/backups -maxdepth 1 -type f -printf '%TY-%Tm-%Td %TT %s %f\n' 2>/dev/null | sort -r | head -n 10 || true
```

Do not include `deploy/.env`, `docker compose config` with interpolated secrets, private keys, tokens, database dumps, or full environment output.

## Production priorities before new features

1. Establish key-only least-privilege deploy access and remove password-based routine administration.
2. Resolve the required reboot and establish a maintenance window before applying the pending OS updates.
3. Verify Compose health, app readiness, migrations, and a backup restore.
4. Record the deployed commit and route/domain ownership.
5. Keep Strata private and disabled on production until the API-key and narrow-firewall bridge described in [OLE operations](OLE_OPERATIONS.md) is explicitly approved.
6. Only after the production baseline is verified, schedule the quest/reward UX vertical slice from [the product vision](PRODUCT_VISION.md).
