# Public /play deployment

Live entry: **https://ascend.tdklab.online/play/**. Existing root site and Cloudflare tunnel remain in place. Read [operations/current state/rollback](../../docs/operations/PUBLIC_SIDE_BY_SIDE.md) and [host map](../../docs/operations/INFRASTRUCTURE.md) first.

- Alpha: `/opt/ascend-public`, `compose.alpha.yml`, loopback8084 plus frontend-only `ascend-public-edge` network.
- OLE: `C:\Users\Oleve\AscendPublic`, `compose.ole.yml`, private mTLS18443 gateway/backend/new DB/backup.
- Desktop: source/builds/Strata; never run these Compose projects here.

The `prepare-*` helpers were run once; **do not rerun against live data or regenerate `.env`/keys**. Route/network installation helpers refuse duplicate configuration. They are historical release tools, not a generic startup command. Use exact host-specific `docker compose --env-file ... -f ...` files for normal operations.

The two Dockerfiles and `build-path-release.ps1` describe this release's overlay: verified immutable parent images, two backend cookie-scope files, and a compiled frontend. They do **not** automatically ship arbitrary future backend edits/dependencies. Future product changes need a complete reviewed backend build, appropriate validation and a new release/image manifest, preserving existing volumes/secrets. Frontend must build with `/play/` base and `VITE_CSRF_COOKIE_NAME=ascend_play_csrf`; backend must retain `COOKIE_NAME_PREFIX=ascend_play`, `COOKIE_PATH_PREFIX=/play`, Secure cookies and private mTLS/audio/model configuration.

`smoke-origin.py` made a temporary synthetic account on the initially empty new public DB, verified the real public path and deleted only that account. It deliberately refuses nonempty data. Never run integration fixtures against this `player` DB; suite fixtures use the separate disposable test DB. Use GET readiness for normal health checks.

Keep the old web's additive route and external frontend network declaration. Backups/rollback must preserve root/main/A/public data. No `down -v`, prune, all-project stop, private preview publication or Cloudflare account change is needed. Internal TLS certificates expire; follow the runbook's expiry/rotation requirements.
