# Two-version private OLE comparison

**SUPERSEDED by operator:** [A consolidation/B archival](ASCEND_A_CONSOLIDATION.md), 2026-11-15. Retained history only; do not recreate B or apply the old frozen-A assumption.

**2026-11-15 override:** B now uses [Daily five/schema 0010](../implementation/DAILY_FIVE_2026-11-15.md), after prior signup/phone release 0009. A remains the original 0007 snapshot. Both keep separate volumes; the one temporary B QA account was deleted after testing. Main signup data was not copied or reset. Existing `:20261114` B image-tag names have been repointed to the current tested images; do not infer content/schema from their date suffix.

**ID:** `OPS-COMPARE-001` · **Date:** 2026-11-14, Asia/Kolkata  
**Authority:** operator requested both versions side by side on OLE and visible on this desktop.

| App | Version / source | Private OLE endpoint | Desktop endpoint |
| --- | --- | --- | --- |
| A | Before behavior design; schema 0007; backend/frontend from `Ascend-before-behavior-20261114.tar` | `127.0.0.1:8082` | `http://localhost:18082/preview/` |
| B | Current behavior design; schema 0008; pinned copies of the already-tested main images | `127.0.0.1:8083` | `http://127.0.0.1:18083/preview/` |
| Comparison | Captured A/B screenshots with links to the live apps | B `/preview/comparison.html` | `http://127.0.0.1:18083/preview/comparison.html` |

Project `ascend-compare`, folder `C:\Users\Oleve\AscendCompare`. Six containers: two web, two backend, two Postgres. Independent `a_pgdata`/`b_pgdata` volumes and networks; neither database is connected to the main app's network. Each has its own DB password/JWT secret and the same synthetic profile/Career quest. No real account, database dump or personal sources were cloned. No voice worker/provider credentials are included. Optional AI uses the existing private Strata bridge, with the same model settings.

The seeded `comparison@example.com` accounts are synthetic only. Private preview entry auto-signs into those accounts; this is intentionally a local sandbox, not a public authentication design. Random demo/DB/JWT values live only in OLE's private `.env` and generated preview bootstrap. Never publish this preview configuration or copy that generated configuration into source/evidence. Ordinary product authentication code is unchanged. Desktop URLs use different hostnames because HttpOnly cookies are not isolated by port.

The entry page opens the common CV quest. B expands its optional plan panel for comparison only; the product's normal panel remains collapsed. Screenshots on the comparison page are labelled captured previews, not live iframes. The buttons launch the actual apps.

Deployment source is `deploy/compare/{docker-compose.yml,prepare.ps1,start.ps1,seed.py,comparison.html}`. The old source was extracted only from `./backend` and `./frontend`; the main `.env` was not read/copied. B images are pinned as `ascend-compare-new-{backend,web}:20261114`; A has separate old-image tags. Main `player-system` remains running unchanged. Temporary build task `AscendCompareBuild20261114` was removed.

Desktop SSH forwarding (use documented key and host verification):

```powershell
ssh -N -L 127.0.0.1:18082:127.0.0.1:8082 -L 127.0.0.1:18083:127.0.0.1:8083 `
  -i E:\Local_LLM\infrastructure\ssh\laptop_worker_ed25519 `
  -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes `
  -o UserKnownHostsFile=E:\Local_LLM\infrastructure\ssh\known_hosts `
  -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 Oleve@192.168.1.7
```

The forward lasts while its desktop SSH process runs. All application/DB containers are on OLE. Stop only this comparison with `docker compose stop` in `C:\Users\Oleve\AscendCompare`; do not stop the main project or remove volumes to close a preview. No automatic reset is provided; actions persist independently.

Verification: both live apps healthy; A's actual UI lacks the new plan; B's real API/browser save→reload→remove succeeded. Logs/screenshots are in `output/comparison/2026-11-14`. These checks verify the comparison works; they are not a human-efficacy experiment. Alpha is unchanged.
