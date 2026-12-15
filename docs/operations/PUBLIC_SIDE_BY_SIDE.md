# Ascend /play alongside the existing site

**ID:** `OPS-PUBLIC-001` · **Release:** `ascend-public-20261116` · **Date:**2026-11-16, Asia/Kolkata · **Status:** deployed; public smoke test passed.

**New site:** [ascend.tdklab.online/play/](https://ascend.tdklab.online/play/). **Existing site:** [ascend.tdklab.online/](https://ascend.tdklab.online/). Both use the existing hostname and Cloudflare tunnel. No Cloudflare account login, new tunnel/connector, DNS record or hostname change was used. The operator declined account login and redirected work to deployment; earlier subdomain/new-tunnel proposals below are superseded. Source: `deploy/public/`; [host map](INFRASTRUCTURE.md).

## Deployed routing and data ownership

```mermaid
flowchart LR
  CF[Existing Cloudflare tunnel] --> Old[Alpha old origin: 8083]
  Old -->|Root and /api unchanged| Legacy[Existing Alpha backend and DB]
  Old -->|/play/ only| Web[New Alpha frontend]
  Web -->|mTLS: OLE18443| API[New OLE backend]
  API --> DB[(Separate public PostgreSQL)]
  API --> Audio[Existing OLE speech]
  API --> Bridge[OLE18090 bridge]
  Bridge --> Strata[Desktop Strata]
```

Alpha's legacy nginx received only a marked `/play` redirect and `/play/` proxy block. Config was backed up, syntax-checked and gracefully reloaded; its container was not recreated. Existing root HTML SHA256 and old API readiness stayed unchanged. Old web additionally joins frontend-only `ascend-public-edge`, persisted in its existing Compose file without restarting/recreating the old stack. Neither backend/DB joins that transit network. Cloudflare, Caddy, existing tunnel ingress and connector token are untouched.

| Host | Current files/services | Purpose |
|---|---|---|
| Alpha | `/opt/ascend-public/compose.alpha.yml`, `ascend-public-web-1` | New frontend, private loopback8084; public entry is `/play/` through old8083 |
| Alpha | `/home/admim/Ascend/deploy/nginx.conf` | Old site plus `ASCEND-PLAY-BEGIN/END` proxy block |
| Alpha | `/home/admim/Ascend/deploy/docker-compose.yml` | Existing services retained; only web gains external `public_edge` network |
| Alpha | `/opt/ascend-public/tls` | Read-only frontend client cert/key and CA certificate |
| Alpha | `/opt/ascend-public/pki` | Root-only private CA/CSRs; never mounted in web |
| Alpha | `/var/backups/ascend-public/<timestamp>` | Old DB dump/catalogue/hash, original nginx/Compose, container/player-count baselines; actual path in `baseline-path` |
| OLE | `C:\Users\Oleve\AscendPublic` | Separate protected `.env`, Compose, server TLS, images/manifests and backups |
| OLE | `ascend-public-backend-1`, `ascend-public-db-1` | New backend, independent JWT/DB secrets and `ascend-public_pgdata`, schema0011 |
| OLE | `ascend-public-api-1`,192.168.1.7:18443 | Client-certificate-required nginx gateway; API8000 and DB5432 stay internal |
| OLE | `ascend-public-backup-1` | Daily02:45 Asia/Kolkata dump;14-day retention on ACL-protected host directory |
| Desktop | `deploy/public/`, ignored `output/runtime/public-hosting/` | Source and test/build evidence; no app/DB hosting |

OLE firewall rule `Ascend-Public-mTLS` scopes18443 to Alpha's direct Wi-Fi192.168.1.2 or desktop-NAT192.168.1.171. Client certificate is still mandatory: request without it returned400, valid verified mTLS returned ready. Server/client certificates last365days, internal CA3650days; check actual `openssl x509 -noout -enddate` and rotate before expiry. Initial CA lacked a key-usage extension required by Python3.14 strict verification; CA/leaves were corrected and strict verification passed. No TLS verification was disabled for the live proxy.

## Same-hostname protections

Frontend build/router/API base is `/play/`; proxy strips it only internally. Backend uses `COOKIE_NAME_PREFIX=ascend_play`, `COOKIE_PATH_PREFIX=/play`, Secure host-only cookies, and its own JWT secret. Refresh/CSRF paths are `/play/api/v1/auth` and `/play/`; root `ps_*` cookies are not consumed or deleted. Browser scan drafts, journey metadata and sound keys are deployment-namespaced; new-app cleanup preserves root-app drafts. Proxy limits are3MB on the new path; raw CV cap stays2MB. `/play/preview/` is404; no demo auto-login was exposed.

Path separation is **not an origin security boundary**: same-origin JavaScript/XSS could affect both applications. Namespacing prevents accidental session/storage interference; stronger origin isolation would require a separate hostname. No such account/DNS change is required for this release.

## Validation and release limits

- New DB reached0011; immediate104KB backup restored into a scratch DB **inside this new DB container only**, revision verified, then only scratch dropped. Old/main/A data was never a test target or migrated/reset.
- **6 backend cookie-scope unit tests,50 frontend tests and `/play/` production build passed.** Existing full backend-suite results remain historical; no new297-test pass is claimed. Scope tests cover coexistence, logout, API prefix and root-draft preservation.
- Full **public HTTPS** synthetic test passed signup, host-only Secure/scoped cookies, wrong-CSRF rejection and valid refresh with synthetic root-cookie names present, onboarding/Home,1.1MB CV through all proxies, five Strata-selected questions with0 unearned XP, and private speech readiness. Deleted only the synthetic player through its account API; public DB left empty for signup.
- First public practice request fell back to bank; subsequent OLE→Strata probe returned valid selection in1.56s and complete public rerun reported `strata_selected`. Initial cause was not proven; bounded timeout/fallback remains. This is connectivity validation, not reliability or human-efficacy proof.
- Real browser loaded **Create your Player**. No blocking runtime error observed; React Router future-version warnings remain. Screenshot: `output/runtime/public-hosting/public-signup.jpg`.
- Old container IDs/images/start times and root HTML compared unchanged, old/new readiness passed. The necessary old nginx/Compose additions are described above; do not claim the old configuration was wholly untouched.

Final metadata: `/opt/ascend-public/smoke-origin.json`; earlier failures retained separately. Source/new image IDs remain in private host manifests. `smoke-origin.py` intentionally requires an empty new DB and deletes only its synthetic account: do not rerun it after tester enrollment. Preparation refuses an existing public `.env`; never regenerate enrolled-user secrets. Old accounts are not automatically available in this independent new database.

Private OLE release snapshot: `C:\Users\Oleve\AscendPublic\releases\public-play-20261116`, including protected config/TLS copies, image IDs and source-archive SHA256. Final read-back found API/backend/DB healthy and the backup process running (that worker has no Docker healthcheck; its dump/restore was validated separately). Temporary desktop TLS staging copies were removed after verification. This release's backend overlay copies only the cookie-scope files over a verified base: future backend feature changes require a full reviewed build, not blindly rerunning that two-file overlay.

## Install prompt (2026-12-09; on main since 2026-12-15, not on public)

`InstallPrompt.tsx`, `public/manifest.json` and icons offer visitors the site as an installable web app; the Android APK is not used because it only reaches `127.0.0.1:18080`. Chrome/Edge show an Install button, iPhone/iPad show the Share steps, and "Not now" is remembered per browser. 59 frontend tests passed; headless Chrome reported no installability errors for a `/play/` build. Not tried on a physical phone. Current frontend source also needs schema 0013 APIs, so it must not be put on the 0011 public backend alone.

## Operations and rollback

Use documented [Alpha SSH/sudo](LINUX_LAN_TESTER_HOST.md) and [OLE access](../OLE_OPERATIONS.md). Alpha checks: `sudo docker compose -f /opt/ascend-public/compose.alpha.yml ps`; old readiness `http://127.0.0.1:8083/api/v1/ready`; new readiness `http://127.0.0.1:8083/play/api/v1/ready`. OLE: from `C:\Users\Oleve\AscendPublic`, use `docker compose --env-file .env -f compose.ole.yml ps` and `exec backup /backup.sh`. Do not run an old project or host-wide command by accident.

Keep the legacy web's external `ascend-public-edge` attachment on recreation; it is now declared in its Compose. Docker/sign-in recovery, desktop Strata/forwards and Alpha's cable DNS/internet dependency remain in the host map. No reboot/power-loss/upstream-outage, off-host backup recovery or native background/full-duplex call guarantee was tested.

Rollback order: back up current configs; remove only marked `/play` locations (or compare saved originals if no intervening edits), syntax-check and gracefully reload old nginx, verify root/API. Remove only added web/public-edge declaration from old Compose and validate; disconnect only that old web attachment if retiring the integration. Then stop only the two new `ascend-public` projects using exact files, retaining DB volume/backups. Never `down -v`, prune, reset old accounts, stop all Docker projects or alter Cloudflare. Remove only the new mTLS firewall rule if unused. Protect CA/host secrets until recovery/retention decisions are made.

The New Quest redesign, additional templates/persona learning, loot/economy and independent native public routing are separate product work. Operator explicitly redirected focus to deployment; no quest redesign was delivered by this hosting release.

## Historical initial subdomain proposal — superseded, do not execute

Everything below records the earlier unimplemented hostname proposal. Use the deployed `/play/` routing, validation and rollback above instead.

## Isolation and intended route

`play.tdklab.online` → existing Cloudflare tunnel, additional route only → Alpha loopback8084/new frontend → mutually authenticated HTTPS to OLE192.168.1.7:18443 → new `ascend-public` backend/DB → existing private Strata bridge and OLE speech.

The old `ascend.tdklab.online` route stays Alpha localhost8083 and `cloud.tdklab.online` stays localhost8080. Their existing web/backend/DB, volumes, credentials and edge configuration are not to be replaced. OLE's existing main/A/demo and unrelated projects are retained. New project `ascend-public` has separate volumes, JWT/database secrets, backups and ordinary signup; no private `/preview` demo bootstrap.

## Deployment steps and current evidence

1. Read-only audit found the existing remote tunnel's ingress contains cloud→8080, ascend→8083, then404. No play route/DNS yet. Cloudflare account access is needed to add its route/record; the connector token is not an account-management credential. Edge dashboard currently requires operator sign-in.
2. `prepare-alpha.sh` verified Alpha identity/current readiness and saved an independent existing DB dump/catalogue/hash, player count and container IDs/image/start times under root-only `/var/backups/ascend-public/<timestamp>`. Catalogue check is not a full old-DB restore test. Existing app/data are not migrated by this deployment.
3. Alpha `/opt/ascend-public` holds separate configuration, frontend client TLS key/cert and private CA files. Only `tls/` is mounted in the web container: the CA private key and server private key are **not** mounted there. Internal server/client certificates last365days; CA3650days. Track expiry and rotate before expiry; Cloudflare handles the separate public certificate.
4. OLE `C:\Users\Oleve\AscendPublic` contains independent private `.env`, server TLS files, configs/backups and tags from the currently running verified main release images. No old image tag/container is replaced. Existing audio/model credentials are reused privately for those shared services; DB/JWT secrets are newly generated. Current-user ACL protects the directory; no secrets enter docs/tool output.
5. `compose.ole.yml` starts only new public DB/backend/mTLS gateway/backup with bounded resources. `start-ole.ps1` validates Compose, starts/waits, runs backup and a scratch restore in **this new public DB container only**; scratch DB is dropped afterward. No existing user DB is a test target.
6. Alpha `compose.alpha.yml` serves its release image only on127.0.0.1:8084 and proxies API requests through certificate-verified mTLS. OLE's new18443 listener requires a client certificate; Windows firewall rule scopes the allowed Alpha/direct-NAT sources. DB/backend/audio/Strata remain unexposed. Positive/negative TLS and full origin tests must pass before the Cloudflare route is added.
7. In the **existing** tunnel add only play→`http://localhost:8084`, retaining the two existing rules/catchall. Add only its missing DNS record. Do not rotate the existing connector token, reinstall/restart the connector, replace Caddy config or change the old hostnames. Public smoke tests and unchanged old-site checks follow; access/domain changes are not yet completed.

## Data, rollback and validation boundaries

New users register in the independent OLE public DB. Existing Alpha/OLE accounts/data are neither copied nor reset; a later migration needs its own decision/restore plan. API cookies are host-only/Secure on the new hostname, with independent signing secret. Background calls/full duplex/clinical effectiveness are not made ready by hosting.

Rollback removes only the new Cloudflare hostname rule/DNS record, stops only the two `ascend-public` Compose projects and removes only the new API firewall rule if unused. Retain new DB volume/backups for recovery; **do not use `down -v` or Docker prune**. Existing route/container baselines permit comparison. Root private CA and host secrets must remain private; revoke/rotate the client certificate if compromised.

Current application-image release was already tested before this hosting task; no fresh app-suite pass is claimed here. Deployment validation must cover schema/restore, mTLS rejection without a client key, origin/public auth and signup isolation, Strata route, no public preview and preservation of old sites. Do not claim a public URL works while Cloudflare routing/sign-in is pending.
