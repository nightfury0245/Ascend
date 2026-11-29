# Ascend A active; B archived

**Physical-host clarification,2026-11-16:** [canonical infrastructure map](INFRASTRUCTURE.md) governs the three-machine roles. This release's OLE-only app/DB statements describe the private main/A deployments; Alpha also retains its pre-existing public stack and currently proxies to its local backend. The agreed Alpha→OLE backend split is pending. Do not confuse Alpha with product A or revive B.

**Later release, 2026-11-15:** A/personal app now schema0011 with [foreground internet calling](../implementation/INTERNET_CALLING_2026-11-15.md). Twilio signup canceled and its worker retired; its onboarding gate below is historical. This record's schema0010 backup/migration evidence describes the preceding consolidation. Routing and B archival boundaries stay in force.

**ID:** `OPS-A-001` · **Date:** 2026-11-15, Asia/Kolkata · **Authority:** operator rejected B, requested its archive, transfer of delivered work into A and a stronger loop. This explicitly supersedes the historical frozen-A comparison instruction. **Alpha (`192.168.1.2`) is a different host and remains untouched.**

## Active routes and runtime

| Entry | Purpose/current state |
| --- | --- |
| `http://localhost:18082/preview/` | Active Ascend A preview; private synthetic demo sign-in, then Home without forced quest/plan panels |
| `http://localhost:18082/` | Active A product entry; private registration enabled; existing A accounts/secret/database preserved |
| `http://127.0.0.1:18080/` | Personal app, same active feature line, separate existing personal DB; no demo-data copy/reset |
| Former B `http://127.0.0.1:18083/...` | Redirect to A on localhost:18082; no B backend or database running |

All app/DB services remain on OLE. Desktop remains editing/Strata/forwarding only. A images `ascend-a-{backend,web}:20261115` carry current backend schema 0010 plus the consolidated frontend. Legacy Compose project/folder name `ascend-compare` remains to preserve volumes and ownership, not to maintain two product versions.

Delivered from B's work: Career CV-first upload/body-size correction, five-question MCQ/true-false practice and checked Strata assembly, backend grading/capped ledger XP, phone-linking UI/gates, saved optional Career start plans and support traces. Start plans remain collapsed/optional. No experimental bootstrap auto-expands them. Research sources/licenses/history remain in docs.

## Stronger loop changes

1. Home → Play daily five opens the first bank question directly via explicit `start=bank`; no second selection screen or model wait on that path.
2. Home reflects server progress: Continue today's five when unfinished; completed score/earned XP and a return-to-real-quests action afterward. No daily reroll or repeat-reward promise.
3. Session creation/answers update the shared overview cache immediately. Live testing caught stale Home state; the fix has a regression test using a fresh, cached overview and a real route round trip.
4. Correct/wrong explanations, persisted answers and the honest receipt remain. Practice never auto-clears a real quest, gives mastery evidence, triggers a call or authorizes data use.

These are friction/progress corrections, not proof of dopamine, retention or learning transfer. Measure comprehension, useful action, burden and voluntary return before adding stronger incentives. [Loop guidance](../vision/ASCEND_A_LOOP.md).

## Data preservation and archive

Before upgrade, A was schema 0007 with one player/one quest. Verified its custom-format dump by restoring `player_a_restorecheck` on A's PostgreSQL and upgrading the copy 0007→0010 with both rows preserved. Live A upgraded with the same counts and zero XP; no merge with B or main occurred. A retains its own JWT/DB password. Main signup data was not recreated.

Private OLE archive: `C:\Users\Oleve\AscendArchives\B-20261115`:

- `a-before-consolidation.dump`, SHA256 `BCBC0259CEDE6884B2464157E528A08A67331A48C351C43A5D47EF548FDCA7AA`.
- `b-before-consolidation.dump`, SHA256 `8EE57558D46A615B8DC43A786BD33CD83835329E7CD4E0174ECF4EAE0432D1CF`.
- `b-images.tar`, SHA256 `EA516DC5855AADE29C6276C775F1A159EE12523727BB8C940AABC4C466A9954B`, containing tagged archived backend/web images.
- `comparison-files-before.tar`, original preview/source/config; private `.env`/nginx/Compose copies under `private/`; original image-ID manifest. These include credentials and must never enter Git/public artifacts.
- B containers/volumes retained, application/backend/database stopped, actual Docker restart policy set to `no`. Source Compose puts them under explicit `archived-b` profile with restart `no`.

Ordinary `deploy/compare/start.ps1` starts **only A** without building/seeding/resetting. The old two-version `prepare.ps1` now refuses to provision; it must not regenerate secrets or revive B. `web_a` publishes OLE loopback8082→80 and old8083→81; nginx81 redirects to A. Historical comparison pages now point to A. No volumes were removed.

Unarchiving B requires a new explicit request and a port/config review; archived `web_b` still declares8083, now owned by A's redirect. Do not run `--profile archived-b up` casually or import B's database into A. Restoring A's earlier dump would discard later writes and requires review/authorization; forward repair is preferred.

## Validation

- Current frontend: **43 tests passed**, production build passed. Backend source is unchanged from the 291-test daily-five release; it was not needlessly rerun.
- A restore-copy and live migrations 0007→0010 passed; original player/quest preserved. Owned service smoke confirmed practice/Career scan/phone settings without writes.
- Browser confirmed A Home, CV-first picker, phone controls and old B `/preview/` redirect to A. No application runtime errors; existing React Router future warnings remain.
- B's three containers observed exited/restart=no; images/file/dump archive retained. Personal frontend updated to the same feature line; personal DB untouched.
- Initial live Home→practice→Home check exposed stale overview state. Fixed shared-cache updates and added a route regression test. After corrected rollout, live A opened its first question in one Home tap and immediately showed “Continue today's five” after returning. At 390×844 there was no horizontal overflow. Screenshots remain private at `output/runtime/consolidation/a-direct-question.png` and `a-home-resume.png`. The synthetic demo has an unanswered practice session, zero practice XP; no quest was completed by this check.

## Calling: actual external gate

Operator delegated route choice and authorized use of the provided test phone/OTP. Read-only Redmi check reports both SIM slots absent; it cannot act as a second-SIM gateway to the Pixel. No provider credentials currently exist. Do not label ringtone simulation or preview audio as a carrier call.

Selected existing adapter: Twilio. Official trial documentation currently lists India, restricts trial calls to verified recipients/sign-up country, and requires verified email/phone. A real signup page was opened: it requires name/email/password and acceptance of provider terms before phone verification. No personal information was entered/submitted, no agreement accepted, no OTP requested/read and no call placed.

The remaining owner action is provider account credentials/terms/identity verification. Browser controls require the owner to enter and submit new credentials, and require action-time confirmation before accepting legally binding terms. The signup form is prepared for handoff. After that stage, provider verification/allow-list/account opt-in and the actual manual transport test still need completion. Recording, scheduling and live conversation remain off/unimplemented as previously documented.

Sources: [Twilio trial requirements](https://www.twilio.com/docs/usage/trials), [signup](https://www.twilio.com/try-twilio), [current phone-link contract](../implementation/SIGNUP_PHONE_RETEST_2026-11-14.md), [calling pilot](../implementation/CALLING_PILOT_2026-11-14.md).
