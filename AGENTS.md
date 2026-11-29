# Ascend operating boundaries

Read `docs/README.md`, `docs/operations/INFRASTRUCTURE.md`, `docs/todo/CURRENT.md` and the relevant implementation/operations records before changing the project.

## Current chat boundary — documentation only, 2026-11-16

Latest operator instruction: **"just do documentation for now"**. In this conversation, continue documentation/research/planning only. Do not resume application edits, deployment, server configuration, migrations, runtime testing or restarts from earlier tasks/backlog unless the operator explicitly resumes that work here. Preserve truthful records of the already completed deployment. This chat-specific boundary does not cancel independently authorized work in other conversations; documentation itself is not authorization to implement its proposals.

## Service placement — current operator direction, 2026-11-16

- **Canonical roles/current release:** Alpha hosts the site; OLE owns the new app's backend/data and small AI; desktop runs Strata. **Public new app is `https://ascend.tdklab.online/play/`**, using the existing Cloudflare hostname/tunnel unchanged. `/play/` routes through a separate Alpha frontend to an isolated OLE `ascend-public` backend/DB via mTLS18443. Original `/` retains its Alpha backend/DB intentionally; do not retire or migrate it. Read `docs/operations/PUBLIC_SIDE_BY_SIDE.md` and the infrastructure map before changes. No Cloudflare login/new tunnel is needed for this deployed path.

- **Alpha access/network exception, 2026-11-16:** operator authorized cable setup and sudo SSH. Desktop guard/NAT/practical peer binding, Alpha cable DNS/HTTPS and automatic recovery after connection reactivation are validated. Dedicated `ascendops` key/sudo works over192.168.137.2 with existing host-key verification; see `docs/operations/LINUX_LAN_TESTER_HOST.md` for exact access/revocation. Temporary setup HTTP service is closed. Preserve existing Alpha services/data; public deployment still needs the documented audit/backup path. No reboot/upstream-outage or spoof-proof-binding claim.

- **Product authority, 2026-11-15:** Ascend **A is active**, B archived by explicit operator request. A/personal app use schema **0011** with foreground internet calling; see `docs/implementation/INTERNET_CALLING_2026-11-15.md`. Do not revive B, run its archived profile/provisioner, overwrite A with B data or delete archived volumes. See `docs/operations/ASCEND_A_CONSOLIDATION.md`. Alpha is a physical host, not the name of product A; retain its existing app/data until audited cutover.
- Practice grading/caps remain server-authoritative; no quiz clears a real quest or grants mastery evidence. Keep immediate start, persisted Home progress and optional/collapsed cue planning; current loop fixes include shared practice-cache updates.

- OLE (`192.168.1.7`, account `Oleve`) owns the private Ascend Docker/backend/PostgreSQL stacks, backups, calling workers and small-model/audio services. Alpha's separate existing stack is observed legacy deployment, not permission to start another desktop stack. OLE also hosts other projects; no host-wide Docker cleanup/reset.
- This desktop is for source editing, frontend builds/unit tests, Strata and private SSH forwarding. Do not start a desktop app/database Docker deployment or recreate the retired localhost:8012 preview.
- Operator requested desktop Hyper-V/VMP and dependent VBS/HVCI disabled after the 2026-11-14 crash. Configuration is applied but requires restart and postboot verification. Do not re-enable them for local tests or apply the desktop removal script on OLE. Preserve existing desktop VM/WSL data. See `docs/operations/DESKTOP_STANDBY_AND_HYPERVISOR.md` for the security tradeoff, rollback and normal-user runtime tasks.
- Database integration tests run on OLE in the separate `player_test` database. Their fixture drops the test schema. Never point them at `player` or a database containing user data. Do not report skipped integration tests as a successful full run.
- Use the key/host verification in `docs/OLE_OPERATIONS.md`. Do not print/copy private keys, full environment files, provider tokens or the operator's full phone number into logs/docs.
- Alpha administration now uses the dedicated desktop key/`ascendops` over192.168.137.2, with original Wi-Fi192.168.1.2/admim preserved. Network/sudo access is authorized; data migration/public-backend cutover still requires the documented audit/backup/validation path. OLE deployment authorization never implies permission to erase Alpha data.
- Preserve OLE's persistent volume and existing account. Back up and verify the migration path before updates. OLE applied an older `0005` without the rollback archive; use forward migrations or a verified backup restore, not a blind downgrade/reapplication.
- One explicit operator-requested main-account reset was completed on 2026-11-14 after verified backup, for fresh signup. Do not repeat it or erase a newly registered account. Main and active A are now schema 0011; B is archived, Alpha unchanged. Private main registration is open. See `docs/implementation/SIGNUP_PHONE_RETEST_2026-11-14.md` for historical reset evidence and phone-link/provider boundaries.

## Calling pilot

Operator explicitly requested **Ascend Voice Demo** on the personal/main app for phone testing; preserve this demo and its synthetic data/session. See `docs/implementation/PHONE_VOICE_TEST_2026-11-15.md`. Native app current0.2.2/code4 includes normal audio-routing permission and trusted-origin delayed playback; do not claim clean-phrase/human speech accuracy from the partial hardware check. No actual user's credentials/account were invented or reset.

**Current route:** operator canceled Twilio setup and chose in-app internet calls. No provider signup/payment is required for this route; do not request Twilio onboarding again. OLE hosts speech and call metadata; desktop hosts Strata. `retired-pstn` worker stays stopped/restart=no; carrier live/verification flags remain false. Historical PSTN code/runbook is `docs/implementation/CALLING_PILOT_2026-11-14.md`.

Internet calls are foreground/manual, owned and device-claimed. Explicit call request and OS microphone permission precede capture; no background recording. Keep audio/dialogue transient, bounded history only in memory, metadata-only audit. Calls cannot grant XP or mutate quests. Do not claim locked-screen ringing, autonomous calling, full-duplex WebRTC, natural speech or independent mobile-data access from the current prototype.

Call dispatch is controlled by the durable outbox and deterministic consent, allow-list, quiet-time and burden gates. Never dial arbitrary client-supplied destinations, retry ambiguous dispatches automatically, grant quest progress from call status, or claim the fixed connection script is a live conversational agent.

Keep existing dirty work intact. Record implementation, validation, deployment and remaining limitations truthfully in the docs; research or synthetic tests do not establish human efficacy.
