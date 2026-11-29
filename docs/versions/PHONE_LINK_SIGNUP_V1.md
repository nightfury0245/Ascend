# Phone linking and signup V1

**ID:** `VERSION-AUTH-PHONE-001` · **Date:** 2026-11-14, Asia/Kolkata · **Status:** deployed to OLE main/comparison B; Alpha unchanged. Branch `feat/core-lanes-v1`; uncommitted work is not a release commit.

Welcome back offers signup when enabled; new-player creation offers sign-in. Player gains phone linking/unlinking with masked verification status. Operator account backed up, restore-verified and reset at their request; fresh signup uses the same email for private pilot enrollment. No replacement password/account generated.

Schema **0009** follows 0008: nullable phone HMAC/last4, legacy consent revocation/prepared-call cancellation, guarded downgrade. Worker retains server allow-list and every calling gate, now requiring matching account phone linkage. No provider/OTP/live conversation delivered.

Validation: 277 backend tests on OLE, 36 frontend tests, production build, restored-copy migration, main/B readiness, browser auth switches and synthetic phone link/unlink, Redmi fresh-signup visual check. Pixel relaunch passed; locked-screen visual confirmation unavailable. A stays previous baseline. [Implementation, reset/backup and rollback boundaries](../implementation/SIGNUP_PHONE_RETEST_2026-11-14.md).
