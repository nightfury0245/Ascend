# Local adaptive support evidence

**Hosting superseded, 2026-11-14:** the desktop preview/database described below have been retired. Use OLE through desktop `http://127.0.0.1:18080` while its SSH forward runs. The old synthetic account is not an OLE login. OLE retains its original account/data. See [current release](../../../docs/versions/OLE_VOICE_PILOT_2026-11-14.md). Historical trial inputs/outputs below remain valid as archived evidence.

Start with [the result record](../../../docs/research/ADAPTIVE_SUPPORT_INTEGRATION_RESULTS_2026-11-14.md) or [the final API trial](app-final/index.html). Reports contain synthetic inputs, raw Strata outputs, served routes, support decisions and timing.

Run order: `career-fast` → `career-validated` → `app-trial` → `career-final-learn` → `career-final-targeted` → `app-final`. Intermediate findings are intentionally retained, not presented as final behavior.

Verification logs: `backend-tests.txt`, `frontend-tests.txt`, `frontend-build.txt`. Screenshots: `../../playwright/support-*-mobile.png`.

Local browser preview: `http://127.0.0.1:8012`. Synthetic account: `support-test@example.com`, password `synthetic-test-passphrase`. It has synthetic progress already recorded. PostgreSQL is loopback-only in the `ascend-support-test` disposable container, capped at 384 MB; its tmpfs data is lost when the container is removed. This is not production or durable user storage.

Strata uses the existing IQ3_S preset on local port 8080. To start it yourself later:

- Command Prompt: `"J:\model\Strata\run-iq3_s.bat"`
- PowerShell: `& 'J:\model\Strata\run-iq3_s.bat'`

Do not start a second model process while one is serving. Alpha and OLE were not updated.
