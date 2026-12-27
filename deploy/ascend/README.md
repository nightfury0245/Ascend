# Ascend on Alpha, for the invited circle

Everything runs on Alpha: website, API, database and nightly backups. It starts with an empty database and shares nothing
with the original site or `/play/`. It is reached only through the Cloudflare Tunnel, at `http://localhost:8085`.

1. `./setup.sh https://<public address>` makes the secrets once.
2. `docker compose up -d --build --wait`
3. `./founders invite "Priya"` prints a one-time invite link.

| To | Run here |
|---|---|
| Send a forgotten-password code | `./founders reset priya@example.com` (check the request is really from them) |
| Read notes from the circle | `./founders feedback` |
| Make a backup now | `docker compose exec backup /backup.sh` |
| Restore | `docker compose exec -T db pg_restore --clean --if-exists --no-owner -U ascend -d ascend < backups/<file>.dump` |
| Update | back up, copy in the new code, `./setup.sh`, `docker compose up -d --build --wait` |
| Go back a version | set `RELEASE` in `.env` to the earlier one, then `docker compose up -d --no-build --wait` |
| Turn on AI | set `AI_ENABLED`, `AI_BASE_URL`, `AI_MODEL`, `AI_API_KEY` in `.env`, then `docker compose up -d backend` |

An earlier version can't run on a newer database: if the update changed the database, restore the backup made before it.
Never run `docker compose down -v`: it deletes everyone's data.
