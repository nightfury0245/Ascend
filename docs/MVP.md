# Ascend MVP: owner's guide

**Branch:** `mvp` · **Written:** 2026-12-15 · **Live on:** your personal/main app on OLE (`player-system`, database schema 0013)

This is the one page to read to know what the MVP is, where it runs, how to use it and how to keep it running. Details live in the linked records.

## What Ascend is

A private life RPG. You pick what matters across five lanes (**Career, Money, Relationships, Workout, Health**). Ascend turns that into small, real quests for today. Clearing them earns XP and levels, builds evidence for your skills, and keeps a record of what you did.

It is not a medical, financial or therapy product. The AI suggests and builds; the server decides rewards.

## Where it runs

| Piece | Where | Notes |
|---|---|---|
| **Main app (the MVP)** | OLE `192.168.1.7`, Docker project `player-system` | Website, API and PostgreSQL. Not on the internet. |
| **Strata (the AI model)** | This desktop, `127.0.0.1:8080` | Used for quest building, follow-up questions and coaching. **Loads only when asked** and unloads after 15 idle minutes. Ascend still works when it is off. |
| **Speech for calls** | OLE (`player-system-audio`) | Speech-to-text and text-to-speech for in-app calls. |
| **Bridge** | Desktop supervisor (`Ascend Desktop Standby` task) | SSH tunnel: desktop `127.0.0.1:18080` → OLE app; OLE → desktop Strata. Also runs the phone reconnect and the Strata gate. |
| Public site `ascend.tdklab.online/play/` | Alpha frontend → OLE `ascend-public` | **Older** release (schema 0011), separate accounts. Not the MVP. |
| Original site `ascend.tdklab.online/` | Alpha | Oldest version, kept on purpose. |

```mermaid
flowchart LR
  Phone[Redmi / Pixel app] -->|wireless ADB| PC[Desktop 127.0.0.1:18080]
  Browser[Browser on the PC] --> PC
  PC -->|SSH tunnel| OLE[OLE main app + database]
  OLE -->|SSH bridge| Strata[Desktop Strata]
  Friend[Friend's laptop on Wi-Fi] -->|key| Gate[Strata gate :8091] --> Strata
```

## How to open it

- **On this PC:** <http://127.0.0.1:18080>
- **On your phones:** the **Ascend** app (Redmi `192.168.1.3`, Pixel `192.168.1.10`). It works on the home Wi-Fi while this PC is on. If it shows the offline screen, wait up to 2 minutes and tap **Try again**.
- **Install as an app on a computer:** Chrome or Edge offers **Install** at the top of the page (the banner can be dismissed with **Not now**).

It does not work over mobile data or away from home yet.

## What you can do

### First run

- **Awakening:** sign up, pick what matters now and set your time and capacity.
- **Act I · First footing:** a short guided start. Ascend opens your first real mission directly. Finishing it can take you to Level 2.

### Status (home)

- Today's plan, your level, XP and current quests.
- **Showing-up streak:** a day counts when you clear a quest with 2+ minutes logged, or finish a Daily five. Rest days and breaks pause it. A missed day can be repaired once a week within 48 hours. A broken streak is never shown as 0.
- **Tomorrow card:** after today's plan is done, or from 7 pm. **Keep** puts a quest into tomorrow's plan; **Swap** offers others.
- **Welcome back** after time away, and a banner while you are on a break.

### Quests

- **Main quest, daily, side, challenge and exploration quests**, linked to goals and milestones.
- **Working on a quest:** instructions and completion checks stay next to the timer. **I'm stuck** and **Make it smaller** help with the same quest; they never create quests or hand out XP.
- **New quest (Quest Builder):** pick a lane, then a style, answer two quick taps and up to three questions Strata asks you. Strata builds a quest for you, with a time estimate and a progress screen you can leave.
  - **Real-world mission:** becomes a normal quest for today, with full XP.
  - **Boss battle:** five questions, graded on the server, 2 XP per right answer.
  - **Match pairs** and **Flashcards:** practice, no XP.
  - Rate it afterwards (Spot on / Too easy / Too hard / Not for me); the next build in that lane uses the rating.
- **Goal recap** for a finished goal.

### Practice

- **Daily five:** five quick questions on your goals and CV skills. Practice XP (Daily five plus Boss battles) is capped at **10 XP a day**. Practice never clears a real quest or proves a skill.

### Scans

- **Career scan:** pick a route (interview, learn a skill, portfolio, job search) and approve the quests it proposes. Upload a **CV up to 10 MB** (PDF, Word or text). Only the list of skills is kept; the file is not stored.
- **Workout scan:** tap-first body, sport and goal choices. Not medical advice.

### Attributes

- Each lane's skills move through **Undiscovered → Aware → Learning → Practicing → Capable → Proven → Mastered**, based on evidence only.
- **Rank** (E → D → C → B → A → S) comes from cleared trials and proofs, not from XP.

### Chronicle

- **Today, Week (weekly review) and History:** XP per day, where your time went, what moved, achievements, the system log and your notes.

### Player (settings)

- Profile, North Star, priorities, time and capacity, protected time, planning data, completion feedback sound.
- **Take a break:** 3 days, 1, 2 or 4 weeks, or until you're back. Plans become rest days and nothing nags you.
- **Call Ascend:** a turn-based voice call inside the app (microphone only after you allow it). Calls never give XP or change quests.
- Devices, password, **export your data** and delete your account.

## When Strata is off or asleep

Strata runs **on demand**: the first request after a quiet spell loads the model (about 1 to 1½ minutes), and 15 minutes without requests unload it again, freeing the graphics card and about 35 GB of RAM. Opening **Quests** or **New quest** wakes it in the background. While a game holds the graphics card, a load is refused instead of fighting the game.

Ascend keeps working. Quests, plans, streaks and Daily five (from the checked question bank) still run. Quest Builder, Strata follow-ups and AI coaching wait until Strata is back.

## Everyday operations (on this PC)

| Task | How |
|---|---|
| **Free the PC for gaming** | Usually nothing: the model unloads after 15 idle minutes and won't load while a game holds the graphics card. To switch it off completely, run `New-Item -ItemType File -Force 'E:\Gigs\Couch\Ascend\output\runtime\desktop\pause-model'; Get-CimInstance Win32_Process \| Where-Object { $_.CommandLine -like '*Strata\serve\server.py*' } \| ForEach-Object { taskkill /PID $_.ProcessId /T /F }`. The file keeps the supervisor from restarting it. |
| **Start Strata again** | Run `Remove-Item 'E:\Gigs\Couch\Ascend\output\runtime\desktop\pause-model'`. The server is back within a minute; the model loads on the next request. |
| **Check status** | `output/runtime/desktop/status.json` shows model, tunnel, gate and phone-link state. |
| **Phones** | Reconnected automatically every 30 s to 2 min (`mobile/android/phone_link.py`, log `output/runtime/desktop/phone-link.log`). Keep **Wireless debugging** on. Turn on **Developer options → Disable adb authorization timeout**, or the phone stops trusting the PC after 7 days and needs a new pairing code. |
| **Friend's access to Strata** | `http://192.168.1.171:8091` with a key from `output/runtime/desktop/friend-keys.txt` (one key per line; delete a line to revoke). Guests can chat and use the API only; no settings, files or tools. Handout: `output/runtime/desktop/strata-for-friend.html`. |
| **Backups** | OLE backs up the database daily at 02:30 and keeps 14 days (`C:\Users\Oleve\Ascend\deploy\backups`). Every deploy also takes its own backup and a source snapshot first. |

## Deploying a change to the MVP

Steps used for every MVP release (details in [OLE_OPERATIONS.md](OLE_OPERATIONS.md)):

1. Run the backend tests on OLE's separate `player_test` database (never the real one) and the frontend tests on this PC.
2. Copy the source to OLE and preview which files change.
3. Back up the database and snapshot the current source (without `.env`).
4. If the database schema changes, rehearse the migration on a restored copy first.
5. Copy the files in, rebuild `backend` and `web`, then check the live app.

**Rollback:** restore the source snapshot (`C:\Users\Oleve\Ascend.pre-<release>-<date>`), rebuild, and, only if the database must go back too, restore the matching `player_*.dump`.

## Release history on `mvp`

| Date | What | Record |
|---|---|---|
| 2026-11 | Core lanes, quests, XP, skills, ranks, Act I, scans, Daily five, adaptive support, in-app calling | [Core Lanes V1](versions/CORE_LANES_V1.md), [Daily five](implementation/DAILY_FIVE_2026-11-15.md), [calling](implementation/INTERNET_CALLING_2026-11-15.md) |
| 2026-11-16 | Quest Builder (schema 0012) | [QUEST_BUILDER](implementation/QUEST_BUILDER_2026-11-16.md) |
| 2026-12-08 | Quest Builder play-test fixes | same record, play-test section |
| 2026-12-08 | Streaks, breaks, Tomorrow card, weekly review, goal recap (schema 0013) | [RETURNING](implementation/RETURNING_2026-12-08.md) |
| 2026-12-15 | CV limit 10 MB, install prompt, phone auto-reconnect, Strata gate | [CV limit](implementation/CV_LIMIT_2026-12-15.md), [phones](../mobile/android/README.md), [desktop](operations/DESKTOP_STANDBY_AND_HYPERVISOR.md) |

## Known limits

- **Home Wi-Fi only.** The phones and PC reach the app through this PC; there is no HTTPS address for the MVP yet.
- **The public site is behind.** `/play/`, A and the demo run older releases with separate accounts; updating them needs its own backup and migration.
- **Phones:** no push notifications or reminders; calls only while the app is open; wireless debugging must stay on.
- **AI quality is unmeasured with real players.** Boss battle answers are written by Strata and can be wrong (seen once in ten live questions); that's why battle XP is small and capped.
- **Not built yet:** reminders, scheduled reports, background calls, bank statement import, offline use, fresh content for weeks 4–6. See the [current to-do](todo/CURRENT.md).
- **Benefit is unproven.** Tests show the app works, not that it changes habits.

## Where to look next

- [Architecture](ARCHITECTURE.md) · [API](API_DOCUMENTATION.md) · [Database schema](DATABASE_SCHEMA.md) · [Testing](TESTING.md)
- [Infrastructure map](operations/INFRASTRUCTURE.md) · [OLE runbook](OLE_OPERATIONS.md) · [Desktop standby](operations/DESKTOP_STANDBY_AND_HYPERVISOR.md)
- [Product vision](PRODUCT_VISION.md) · [Current to-do](todo/CURRENT.md)
