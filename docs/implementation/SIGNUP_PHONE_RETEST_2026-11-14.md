# Signup, phone linking and fresh-account retest

**ID:** `AUTH-PHONE-001` · **Date:** 2026-11-14, Asia/Kolkata · **State:** deployed on OLE main and comparison B; operator account reset completed. Alpha unchanged.

The operator requested visible signup beside Welcome back, an account phone-linking option, reset of their OLE account for fresh signup, and opening the paper-informed test build. This specifically authorizes reset of the reviewed main OLE player; Alpha and synthetic A/B accounts are separate.

## Behavior

- Auth consumes `registration_open`. Sign up is visible beside Welcome back; the new-player form offers Sign in. Switching preserves email/name and clears passwords/errors. Closed servers retain a disabled-signup explanation. OLE registration is enabled for this authorized retest; other deployment defaults remain closed.
- Player has a visible **Phone & calling** shortcut, a country-code phone field, Link/Update and Unlink. It shows masked last-four digits and verified/not-verified state. No required phone questions are added to signup/onboarding.
- Linking does not grant calling consent, send an OTP, verify ownership, request a call or issue XP. No provider exists, so actual verification/SMS/calls remain unavailable. Format acceptance is not evidence that a number exists.

## Data and dispatch boundaries (schema 0009)

`voice_preferences` gains nullable `destination_hash` (keyed HMAC-SHA256) and `destination_last4`. Input accepts an E.164-shaped number after removing spaces, parentheses and hyphens. Only hash/last4 are persisted here; raw input is not returned in settings/errors/audit. The sole full pilot destination remains in private OLE configuration for the existing worker. Linked hash must match that allow-listed destination before previews or dispatch; user input cannot redirect the worker to an arbitrary number.

PUT `/api/v1/voice/phone` takes `{number:string}` (8–32 characters); DELETE unlinks. Both require an authenticated, onboarded account and affect only that player's linkage. GET `/voice/settings` adds `phone_linked`, `phone_matches_pilot`, `phone_verified`; `destination` reflects the saved masked phone. Changing/removing a number disables consent and cancels prepared jobs. Saving an unchanged number does not enable consent. Already-dispatched calls retain the original bounded behavior; unlink cannot recall a dispatched call.

Migration 0009 preserves rows, leaves linkage empty, revokes legacy consent and cancels prepared jobs because earlier consent did not establish a phone link. Downgrade refuses to discard populated linkage. Account deletion cascades to linkage. No full phone is added to telemetry or model inputs.

Before resetting, OLE computes domain-separated HMAC of the existing operator email into private `VOICE_TEST_ACCOUNT_HASH` and clears the obsolete UUID binding. A fresh signup with **the same email** retains pilot eligibility; other emails do not. UUID configuration remains supported. This private enrollment binding is **not email verification**; registration does not verify email. Live dialing and provider verification remain false. Provider/identity review is needed before enabling calls. Rotating the server secret requires re-linking/rebinding.

## Backup and reset

Main OLE contained exactly one player (Anthony Olevester) and two quests. Before changes:

- OLE backup: `deploy/backups/ascend-before-signup-reset-20261114-221225.dump`.
- SHA256: `F79E3996A925820A3E8D03020A270592F44817C1538CC73744C6F131D2D741A1`.
- Verified restore into separate `player_signup_restorecheck`: schema 0008, one player/two quests.
- Source: `C:\Users\Oleve\Ascend-before-signup-20261114-221225.tar`; private pre-change configuration remains in OLE backups.

Reset asserts the reviewed UUID, one player and no active live call before deleting only that player transactionally. No truncation, volume recreation or comparison-account reset. Leave main without a seeded replacement: the operator chooses their password and performs signup. Old sessions end through cascade. Tests use `player_test` and synthetic data.

## Evidence

- Frontend: 36 tests and production build passed. Final phone-link mock returns the settings shape without a controlled-input warning. Existing React Router/dependency notices remain.
- Initial backend: 275 passed; one old test hardcoded migration head 0008. Corrected that assertion and added populated-linkage migration/downgrade coverage. Final full OLE result: **277 passed**, one dependency warning, 104.23 seconds; destructive fixtures used only `player_test`.
- Restore-copy upgrade 0008→0009 passed with one player/two quests preserved. Main and comparison B then upgraded to 0009 and passed readiness. A stays the previous baseline; B retains its own synthetic demo account/database.
- Reset completed for the reviewed main player. Immediately afterward: **zero players and zero account-owned rows**, no replacement account seeded; auth status `setup_required=true`, `registration_open=true`. Old sessions invalidated. Private reset JSON and dump remain on OLE.
- Browser: main OLE assets show Create your Player, Sign in, Welcome back and Sign up; both switches exercised without creating an account. The expected unauthenticated refresh returned 401; no runtime error observed. On B, linked a synthetic number in the real UI, saw masked/unverified state with calling disabled, then unlinked successfully. No call or XP operation.
- Both Android apps relaunched. Redmi screenshot confirms new signup; Pixel launch succeeded but lock screen prevented refreshed-page visual confirmation. No lock bypass/settings change. Real-credential signup is left to the operator.
- Research B preview: `http://127.0.0.1:18083/preview/`; main signup: `http://127.0.0.1:18080/`. Start-plan demo confirmed in browser. Evidence copied to ignored `output/runtime/signup/`; originals remain on OLE. Temporary build task removed.
- Pre-deploy validation caught/fixed a PowerShell newline-formatting issue before service changes. PowerShell 5 also treated Docker progress as an error; reran with explicit native exit checks and independently verified schema/readiness. No failed live schema migration.

## Remaining scope and rollback

No OTP provider, native contacts/SMS/health/audio, live conversation or learned intervention policy is delivered here. Android still uses desktop ADB/SSH forwarding to OLE; desktop restart remains deferred. Signup/linkage success does not establish behavioral efficacy.

Prefer forward repair. Populated-linkage downgrade is guarded. Restoring the database would undo reset and lose later signup/progress; review later writes and obtain authority for that destructive restore. Alpha remains unchanged.
