# Deployment runbook

**Current release boundary, 2026-11-14:** Alpha remains frozen. Adaptive support and migration `0006` were tested only locally; see [implementation/recovery notes](implementation/ADAPTIVE_SUPPORT_2026-11-14.md). `AI_DISABLE_THINKING=true` with `AI_REASONING_BUDGET_TOKENS=0` is the tested optional Strata/Qwen preset, not an automatically applied production setting. Review existing migration `0005` history and back up before any later release. No command below was executed against Alpha or OLE for this integration pass.

Target: your **Linux server laptop**, running Docker, reached through the **Cloudflare Tunnel that already runs on the host** (`cloudflared`).

## Topology

```
Browser ─► https://<your-domain> ─► Cloudflare edge (TLS, DDoS protection, optional Access)
            ─► Cloudflare Tunnel ─► cloudflared (host) ─► 127.0.0.1:8080 ─► web (nginx) ─┬─ website
                                                                                        └─ /api → backend:8000 ─► db:5432
```

- No inbound ports are opened. nginx is published on `127.0.0.1:8080` only, so nothing is reachable from your LAN.
- Postgres and the backend live on an internal Docker network.

## Services (`deploy/docker-compose.yml`)

| Service | Built from | Notes |
|---|---|---|
| `db` | `postgres:16-alpine` | Volume `pgdata`; healthcheck; not published |
| `backend` | `backend/Dockerfile` (python:3.12-slim) | Non-root, read-only filesystem; runs `alembic upgrade head` then uvicorn; healthcheck `/api/v1/ready`; API docs off |
| `web` | `frontend/Dockerfile` (Node build → nginx) | Website + `/api` proxy; CSP, HSTS, frame and content-type headers; `limit_req` on auth (10/min) and API; config mounted from `deploy/nginx.conf` |
| `backup` | `deploy/backup/` | Daily `pg_dump -Fc` at `BACKUP_TIME`, verified with `pg_restore --list`, kept `BACKUP_KEEP_DAYS` (14), optional `age` encryption, into `deploy/backups/` |

All services use `restart: unless-stopped`, so the app comes back after a reboot or crash and the data stays in `pgdata`.

## First deploy

1. **Install Docker** on the server (Docker Engine + compose plugin):
   ```bash
   curl -fsSL https://get.docker.com | sh
   sudo usermod -aG docker $USER   # log out and back in
   ```
2. **Get the code** onto the server: copy the `progress-tracker` folder (or `git clone` it from your machine), then:
   ```bash
   cd progress-tracker/deploy
   cp .env.example .env
   sed -i "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(openssl rand -hex 32)|" .env
   sed -i "s|^JWT_SECRET=.*|JWT_SECRET=$(openssl rand -hex 48)|" .env
   ```
   Check `DEFAULT_TIMEZONE` and leave `COOKIE_SECURE=true` (Cloudflare serves HTTPS).
3. **Start it:**
   ```bash
   docker compose up -d --build
   docker compose ps            # db, backend and web should become "healthy"
   curl -s localhost:8080/api/v1/ready
   ```
4. **Point the tunnel at it.** In the Cloudflare dashboard (Zero Trust → Networks → Tunnels → your tunnel → Public hostname), set your hostname's service to `http://localhost:8080`. If you manage the tunnel with a local `config.yml` instead, add:
   ```yaml
   ingress:
     - hostname: player.your-domain.com
       service: http://localhost:8080
     - service: http_status:404
   ```
   then `sudo systemctl restart cloudflared`.
5. **Open your domain** and create your Player. Registration closes as soon as it exists.
6. **Recommended second lock:** Cloudflare Zero Trust → Access → Applications → add a self-hosted app for the hostname with an "emails: your address" policy (one-time PIN). Free, no code changes.

## Operations

| Task | Command (from `deploy/`) |
|---|---|
| Update | `git pull && docker compose up -d --build` (migrations run automatically) |
| Status | `docker compose ps` |
| Logs | `docker compose logs -f backend` (JSON lines; no quest text or notes) |
| Backup now | `docker compose exec backup /backup.sh` |
| List backups | `ls -lh backups/` |
| Restore | `docker compose exec -T db pg_restore --clean --if-exists --no-owner -U player -d player < backups/<file>.dump` |
| Restore (encrypted) | `age -d -i key.txt backups/<file>.dump.age \| docker compose exec -T db pg_restore --clean --if-exists --no-owner -U player -d player` |
| Stop / start | `docker compose stop` / `docker compose start` |

## Upgrading to Core Lanes V1

Migration `0002` replaces the six attributes with five lanes. It drops data it can't map, and it can't be undone ([DATA-CLV1-001](data/CORE_LANES_V1_MIGRATION.md)). It runs automatically when the new backend starts, so:

1. `docker compose exec backup /backup.sh`, then confirm the new file in `ls -lh backups/` and copy it off the machine.
2. `git pull && docker compose up -d --build`.
3. `docker compose logs backend | grep -i alembic` shows `0001 -> 0002`. Open the site and check your lanes, quests and goals.
4. To roll back: check out the previous version, rebuild, and use the **Restore** command above with that backup.

## Optional local Strata responses

The AI gateway is disabled by default and only returns validated proposals; it never writes Player state. When Strata runs on the **same host** as Docker, add these values to `deploy/.env`:

```dotenv
AI_ENABLED=true
AI_BASE_URL=http://host.docker.internal:8080/v1
AI_MODEL=qwen3.8-flash-next-iq3_s
AI_API_KEY=<the Strata API key>
AI_TIMEOUT_SECONDS=30
AI_MAX_TOKENS=600
AI_REASONING_BUDGET_TOKENS=384
```

`host.docker.internal` is mapped only inside the backend container; it does not publish Strata or open a network port. Keep Strata bound to localhost with an API key. If Strata and the Player System are on different machines, do not expose port 8080 publicly: use an authenticated outbound bridge before enabling this integration.

Copy `deploy/backups/` off the laptop regularly (second disk or cloud storage): a backup on the same disk doesn't survive that disk dying.

## Laptop-as-server checklist

- Don't sleep on lid close: in `/etc/systemd/logind.conf` set `HandleLidSwitch=ignore` and `HandleLidSwitchExternalPower=ignore`, then `sudo systemctl restart systemd-logind`.
- Enable Docker at boot: `sudo systemctl enable docker`.
- Automatic security updates (Ubuntu/Debian: `sudo apt install unattended-upgrades`).
- Keep disk encryption on. Use a UPS if you can.
- Optional uptime check: any free monitor pointed at `https://<your-domain>/api/v1/health`.

## Verified so far

- `docker compose config` validates the stack.
- The backend starts in production mode (`ENVIRONMENT=production`): migrations run, `/ready` is OK, API docs return 404.
- The backup script produced a dump that restored into a fresh database with identical row counts.
- The website, served by the backend, passes the full e2e suite including a restart.

## Troubleshooting

| Symptom in `docker compose logs backend` | Cause and fix |
|---|---|
| `failed to resolve host '…@db'` | Older version put the password inside the database URL, so an `@` in it broke the URL. Fixed: the password is now passed on its own (`DATABASE_PASSWORD`). Update the code and `docker compose up -d --build`. Your existing password and data stay as they are |
| `password authentication failed` | `POSTGRES_PASSWORD` in `.env` changed after the database was first created; Postgres keeps the password it was created with. Run `sh sync-db-password.sh` from `deploy/`: it sets the database password to the one in `.env` and restarts the app. All data is kept |
| `web` stays "waiting" | It waits for the backend to be healthy; check the backend log first |

First build on the server: done 8 Nov 2026. Images built, Postgres initialised, the backup service scheduled its first run.
