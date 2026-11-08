# Deployment

Target: your **dedicated server laptop**, running Docker, reached through your existing **Cloudflare Tunnel** and domain.
Status: **Plan confirmed. The compose files and scripts are written and tested in Milestone 6.** This page will then become a step-by-step runbook.

## Topology

```
Browser ─► https://<your-domain> ─► Cloudflare edge (TLS, DDoS protection, optional Access)
            ─► Cloudflare Tunnel ─► cloudflared ─► nginx:80 ─┬─ static website
                                                              └─ /api → backend:8000 ─► postgres:5432
```

- No inbound ports are opened on the server. The tunnel dials out.
- Only nginx is published to the tunnel. Postgres and the backend live on an internal Docker network.
- The tunnel can run as a compose service (`cloudflared` with `TUNNEL_TOKEN`) or with your existing host install pointed at `http://localhost:8080`. Both are documented. Pick whichever matches your current tunnel setup.

## Services (deploy/docker-compose.yml)

| Service | Image | Notes |
|---|---|---|
| `db` | `postgres:16-alpine` | Named volume `pgdata`; healthcheck; not published |
| `backend` | built from `backend/Dockerfile` (python:3.12-slim) | Runs `alembic upgrade head` on start, then uvicorn; non-root user; healthcheck `/api/v1/ready` |
| `web` | built from `frontend/Dockerfile` (Node build stage → nginx:alpine) | Serves the website and proxies `/api`; security headers; `limit_req` on `/api/v1/auth/` |
| `backup` | `postgres:16-alpine` + cron script | Nightly `pg_dump -Fc` to `./backups`, 14-day retention, optional `age` encryption |
| `cloudflared` | `cloudflare/cloudflared` | Optional, when the tunnel runs in compose |

All services use `restart: unless-stopped`, so the app comes back after a reboot and data persists in the `pgdata` volume (MVP done-criterion 12).

## Configuration (.env, never committed)

```
DOMAIN=player.example.com
POSTGRES_PASSWORD=<long random>
JWT_SECRET=<64+ random bytes>
ALLOW_REGISTRATION=false            # first-run /auth/setup still works once
COOKIE_SECURE=true
TZ_DEFAULT=Asia/Kolkata
AI_ENABLED=false                    # optional, Milestone 5
AI_BASE_URL= AI_MODEL= AI_API_KEY=  # server-side only, never sent to the browser
TUNNEL_TOKEN=                       # only if cloudflared runs in compose
BACKUP_ENCRYPTION_RECIPIENT=        # optional age public key
```

## First deploy (outline)

1. Install Docker Engine and the compose plugin on the server laptop.
2. `git clone` the repository and copy `deploy/.env.example` to `deploy/.env`, then fill in the values.
3. `docker compose -f deploy/docker-compose.yml up -d --build`
4. Point the Cloudflare Tunnel's public hostname at `http://web:80` (compose) or `http://localhost:8080` (host cloudflared).
5. Open the domain and complete first-run setup. Registration then closes.
6. Recommended: add a **Cloudflare Access** policy (email one-time PIN) in front of the domain for a second lock.

## Operations

| Task | Command |
|---|---|
| Update | `git pull && docker compose up -d --build` (migrations run automatically) |
| Logs | `docker compose logs -f backend` (JSON, no personal content) |
| Backup now | `docker compose exec backup /backup.sh` |
| Restore | `docker compose exec -T db pg_restore --clean -d player < backups/<file>.dump` |
| Off-machine copy | Recommended: sync `./backups` to a second disk or cloud storage weekly |

## Laptop-as-server notes

- Disable sleep on lid close and on AC power. Plug it into a UPS if possible.
- Enable automatic security updates. Keep disk encryption on.
- The backend's health endpoint can be watched by a free uptime monitor through the domain.
