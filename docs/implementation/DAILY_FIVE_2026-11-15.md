# Daily five: reusable goal-linked practice games

**ID:** `GAMES-001` · **Date:** 2026-11-15, Asia/Kolkata · **Branch:** `feat/core-lanes-v1` · **State:** deployed OLE main/B at schema 0010; A/Alpha unchanged. Working-tree changes remain uncommitted.

## User flow

Home has a Daily five card; Quests has Quick challenge, and supported active quest briefs link to a goal/quest-aware challenge. Five questions, one answer/check/explanation/next cycle each, with a clear finish. No countdown, lives or questionnaire. The first real-world scan/mission remains primary.

**Play daily five** samples a checked set instantly. **Generate challenge** asks Strata to assemble allowed template IDs, with a maximum 10-second request budget and bank fallback. MCQ and true/false use the actual adapted MIT Gist component through an explicit renderer registry. [Repository/license research and source provenance](../research/GAME_TEMPLATE_REUSE_2026-11-15.md) distinguishes integrated code from future candidates.

Thirty-six original question templates cover Python, web/backend, AI/data, interview readiness, money concepts and workout terminology/arithmetic. Python length checks have generated numeric variants. This is a limited introductory bank, not arbitrary AI-authored questions or complete coverage of every career specialization. Strata cannot generate executable code or replace checked answer keys.

The server uses an owned goal/quest and CV-mentioned skills to suggest a supported topic; the user may choose another. Incompatible goal-lane associations are dropped. Health/Relationship-specific quiz generation is not claimed. Only topic/candidate IDs/prompts go to Strata, never raw CV, notes, identifiers or health details. Profile-AI-off uses the bank.

## API and persistence (schema 0010)

All routes require authenticated, onboarded, full-scope account access. Requests reject extra fields.

| Method | Path under `/api/v1` | Contract |
| --- | --- | --- |
| GET | `/practice?goal_id=&quest_id=` | Read-only overview, supported topics/templates, recommendation and today's saved session; no session/reward creation |
| POST | `/practice/sessions` | `{topic_key?,goal_id?,quest_id?,mode:bank\|ai}`; locks player, validates references, creates/resumes one session per player/local date; cannot reroll an existing set |
| GET | `/practice/sessions/{id}` | Owned saved session, public prompts/options and previously recorded feedback |
| POST | `/practice/sessions/{id}/answers` | `{question_index:0..4,selected_index:0..3}` strict integers; validates actual option bounds/current position, locks and grades once; identical retry replays state, changed answer conflicts |

`practice_sessions` stores owned UUID, creation local date, topic/attribute, nullable goal/quest references, context title, bank/AI/fallback source, policy version, private question snapshots/keys, answer history/timestamps, completion timestamp and XP awarded. Player deletion cascades; goal/quest deletion clears the reference. Unique `(player_id,local_date)` prevents parallel regeneration. Populated sessions block destructive downgrade. Session content survives question-bank changes.

Answer keys/explanations are omitted until an answer is recorded, including in generic account exports of question content. Recorded feedback remains in the owner's export. Content IDs and public bank facts are not a cheating-proof examination system; players may look up concepts. Clients cannot submit their own grade/XP or alter a recorded answer.

## Rewards and traces

Two XP per correct answer after all five are answered, capped at 10 for the completion date using existing player/ledger uniqueness. No XP for opening, selecting a topic, generating, uploading a CV or an all-wrong set. Completion replay cannot issue another ledger row. Practice has its own receipt/log; it does not clear or start a real-world quest, grant skill evidence, invoke the first-real-clear Level 2 bridge, change calling consent or issue coins/equipment. Quiz success is not proof of real-world mastery.

Correct states use text/color and optional existing muted completion sound; reduced-motion preference suppresses animation. Progress saves after each answer; reload resumes at the next unanswered question. A selection not yet checked is not recorded. No private localStorage answer/credential cache is added. The present overview is per local date; cross-midnight discovery of an unfinished older session remains a UX extension, while its owned API record persists.

Strata requests produce normal `ai_requests` metadata without raw prompts/private input. Real synthetic inputs/outputs are captured separately in private runtime evidence for this release only. Production player answer logs remain account-owned, not exported to a model or a third-party analytics service.

## Career CV correction

The CV upload already existed. It is now before outcomes, with an explicitly labelled file picker. PDF/DOCX/TXT/MD up to 2,000,000 bytes remain optional; only recognized skills/hash/filename provenance are retained, not original file/text. Changed nginx body limit 1m→3m because base64 turns a 2 MB file into about 2.67 MB JSON. The backend byte limit remains enforced. No OCR/native document-reader claim is added.

## Deployment safeguards and evidence

- Before changes, main schema 0009 had zero players/quests from the earlier authorized reset. This release does **not** reset/recreate accounts.
- Backup: OLE `deploy/backups/ascend-before-practice-20261115-042152.dump`; SHA256 `BE980313CCF60BC5A693A3C2CDD34DCAAA25A462BCC55C86E05319A76BCCBD7E`. Restore verification uses separate `player_practice_restorecheck`. Pre-change source `C:\Users\Oleve\Ascend-before-practice-20261115-042152.tar`.
- Frontend: **39 tests passed**, production build passed, including CV-first/upload request, server-locked feedback and resume.
- Initial backend run: 286 passed/5 failed. Fixed live-registration flag leaking into test configuration, unsupported completion-log source and too-short fallback-source column. Also rejected empty AI ID arrays and redacted unanswered keys from exports. Final full OLE backend: **291 passed**, one dependency warning, 147.05 seconds, using only `player_test`.
- Real Strata batch: five topics selected valid sets in 4.534–5.977 seconds; initial Python request fell back after 10.119 seconds. All six produced valid playable questions, zero player/reward changes. This is availability/template validation, not evidence of learning or engagement benefit.
- Restore-copy 0009→0010 passed. Main/B readiness pass at 0010; main still zero players/practice sessions, without a replacement signup. B backup and old-image tags retained. A/Alpha unchanged.
- Temporary B QA account exercised actual login/onboarding, Strata Python assembly (**4513 ms**, status ok), feedback, reload/resume and one deliberate error: **4/5 → +8 practice XP**. Ledger/receipt agreed, no call/skill evidence/real-quest clearance. QA account/data then deleted; visible demo daily set remains unconsumed.
- Browser **390×844** passed game/receipt/CV layout and no-horizontal-overflow checks. A **1,100,000-byte synthetic TXT CV** uploaded through live B nginx, retaining Python/SQL mentions. No real CV read/uploaded.
- Redmi native-picker check was blocked by lock screen. No lock bypass/credential entry/success claim. Restored exact main reverse mapping `tcp:18080 → tcp:18080`, relaunched Ascend and removed created phone diagnostic files. Native WebView picker check remains pending.
- Evidence: private ignored `output/runtime/practice/`, with original OLE runtime/practice logs. Temporary build tasks and QA credential files removed. Main signup and calling/provider/consent settings unchanged.

Use OLE `player_test` only for destructive fixtures. Keep all app/database/worker hosting on OLE, Strata on desktop, and existing private SSH forwarding. Main and comparison B are deployment targets; A/Alpha remain unchanged. Temporary interactive build tasks must be removed afterward. Forward repair preferred; restoring backup would discard later signup/progress and needs review, not automatic rollback.

## Remaining work

Expand and review topic-specific curricula; implement licensed matching/sorting/flashcard/RPG adapters; evaluate real-user learning transfer/burden; add weak-concept review with an explicit data contract. No unlicensed code/assets, arbitrary H5P imports, client-authoritative XP, native phone features, provider/OTP/calls or claims of a measured dopamine cycle are included.
