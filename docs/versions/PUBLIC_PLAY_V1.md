# Public /play V1

**ID:** `REL-PUBLIC-20261116` · **State:** deployed,2026-11-16 Asia/Kolkata · **Release tag:** `ascend-public-20261116` · **Schema:**0011, unchanged by path support.

New entry [ascend.tdklab.online/play/](https://ascend.tdklab.online/play/) coexists with the original root site through its existing Cloudflare tunnel/hostname. No new DNS/tunnel/account login was used. [Operations, evidence and rollback](../operations/PUBLIC_SIDE_BY_SIDE.md); [infrastructure v1.1](../operations/INFRASTRUCTURE.md).

Alpha serves the new path frontend and OLE serves an independent `ascend-public` backend/DB/backup behind client-certificate-required HTTPS18443. Desktop remains Strata brain. Old Alpha root stack and OLE main/A/demo/data remain; no user data migration/reset. New DB/JWT credentials are independent, with regular fresh signup and no private preview auto-login.

Path compatibility adds configurable cookie name/path prefixes (defaults preserve root `ps_*` behavior), frontend API/router/build base, and deployment-scoped browser storage. New public release uses `ascend_play_*` cookies scoped to `/play/`; default private/root releases were not redeployed. Same-origin path separation is not an XSS security boundary. No new DB migration is introduced by these settings.

Validated:0011 dump/scratch restore on only the new DB instance,6 cookie-scope unit tests,50 frontend tests/build, public synthetic signup/CSRF-refresh/Home/1.1MB CV/real Strata-selected five-question practice/worker readiness, synthetic account cleanup and real browser signup rendering. Old root HTML and original container identities/start times stayed unchanged; nginx additions were validated/gracefully reloaded. One initial model call fell back; subsequent probe/full rerun passed, so no reliability guarantee is inferred.

Immutable parent/new image IDs, source/archive hashes and private environment/certificates stay in host manifests/archives, never copied into public docs. Rollback removes only new path/network additions and stops only the two new projects while retaining all DB volumes/backups. No Cloudflare change is needed for rollback.

Quest redesign, background/full-duplex calling, independent native routing, human-efficacy proof, off-host restore and reboot/outage recovery are outside this release. Follow current runbook; do not execute the superseded subdomain proposal.
