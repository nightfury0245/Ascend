# Quest Builder (schema 0012)

**ID:** `IMPL-QB-001` · **Date:** 2026-11-16, Asia/Kolkata · **Status:** deployed 2026-11-16 to the OLE **main/personal** stack (`player-system`, schema 0012). A (`ascend-compare`), public (`ascend-public`) and `player-demo` are **not** updated.

Operator request: "New quest" should ask the lane, then the game, then niche questions that build a persona, let Strata take its time building a non-generic quest with an ETA, and take easy feedback. Operator choices (2026-11-16): play *styles* rather than separate engines; keep the practice reward rule; hybrid questions (fixed taps, then Strata follow-ups). Reuse existing MIT game UIs rather than drawing everything from scratch.

## Flow

1. **Lane:** Money, Career, Relationships, Workout or Health.
2. **Style:** Real-world mission, Boss battle, Match pairs or Flashcards.
3. **About you:** two fixed tap questions per lane (instant). Strata then asks up to three follow-ups, one at a time, each with 3–4 tap options plus free text (200 characters at most). Follow-ups use a 192-token thinking cap and a 25 s timeout. If a follow-up is unusable or repeats an earlier question, the flow goes straight to the build. The player can also "Build it now" after two answers. When the player lets the planner use their profile, their last answers for a lane are offered for reuse.
4. **Build:** `POST /quest-builder/builds` returns 202 at once, and a FastAPI background task asks Strata after the request's transaction commits.
   - **Strata settings:** at least 1024 thinking tokens, a timeout of at least 150 s, and one retry when a reply is rejected or dropped.
   - **ETA:** the average real latency of the last five successful builds of that style, plus 15%. With no history, a token estimate is used instead.
   - **Progress screen:** a progress bar, four stages and the answers so far. Polling runs every 2 s.
   - **Leaving early:** the player can leave, and a "Built for you" strip on Quests links back to the build.
   - **Orphaned builds:** a build left behind by a restart is marked failed after ETA×3+120 s.
5. **Play:**
   - **Mission:** becomes a normal `source=ai` side quest for today; it earns normal quest XP and goes through the normal clear flow.
   - **Boss battle:** five server-graded questions. Each answer is final once recorded.
   - **Match / Flashcards:** checked on the device.
6. **Feedback:** one tap: Spot on / Too easy / Too hard / Not for me. The next build in that lane receives the last rating in its prompt.

Every build shows the persona Strata inferred ("Built for you…") and why the quest fits.

## Rewards and trust boundaries

- **Strata's output is untrusted:** `domain/quest_builder.check_content` validates every field (exact counts, lengths, distinct options, one in-range key). A mission title that is a planning or setup step (the existing `SETUP_ACTION` rule) is rejected.
- **Answer keys stay on the server:** battle keys and explanations are returned only for questions already answered.
- **Battle XP:** 2 per correct answer, on ledger key `battle:<local date>`. It shares the **10 XP/day** cap with Daily five (`practice:<date>`). It never clears a quest and never creates evidence.
- **Match and Flashcards pay nothing.** Match pairs travel to the device for instant feedback, which is safe only because the round pays no XP.
- **Change of policy:** unlike Daily five, the battle keys here are written by Strata, not taken from the checked bank. The tradeoff is accepted for niche content because the XP is capped and the UI says "it can make mistakes". This deliberately relaxes the RESEARCH-GAMES-001 "no AI-authored reward-bearing keys" stance for this capped, labelled path only.
- **Prompts:** they forbid medical, diet, medication and financial advice, ask for beginner-safe health and workout steps, and treat answers as data.
- **Telemetry:** only metadata is logged, in `ai_requests` (features `quest_followup`, `quest_build_<style>`).

## Reused UI (licenses verified 2026-11-16 via GitHub API)

| Source | License | Use |
| --- | --- | --- |
| Gist `d31b0b2` | MIT | Existing adapted `MultipleChoice` card, reused inside the Boss battle. |
| StudyDeck `f0f02f8` | MIT | Match board, tile pop/shake, flip card and confetti CSS, adapted into `MatchPairs`, `Flashcards` and `Confetti`. Notice at `/licenses/studydeck-MIT.txt`. |
| Algebrawl, React Duolingo | **no license** | Not copied. The boss battle (HP bar, hit/taunt animations) is Ascend's own code. |
| react-quiz-component, H5P, Lingo | MIT | Not used: react-quiz grades on the client; H5P content packages need separate rights checks; Lingo is a full app. |

## Validation (2026-11-16)

- **Backend on OLE `player_test`:** 316 tests, all passed, none skipped. This includes 7 new unit tests and 6 new integration tests:
  - follow-ups;
  - the background battle build with hidden keys, the shared daily cap and one-time grading;
  - mission accept, idempotent;
  - feedback reaching the next prompt;
  - the ETA learning from real builds;
  - one retry, then an honest failure;
  - guards for AI off, too few answers, one build at a time, and ownership.
- **Frontend (desktop):** 53 tests pass, 3 of them new (wizard order and request body, ETA → battle → feedback, match/flashcard mechanics). The production build passes.
- **Live Strata (throwaway container, no DB):**
  - **Follow-up:** valid, 10.4 s.
  - **Battle:** valid, 22.6 s, 747 tokens; boss "The Ghost Job", targeting a no-experience blocker.
  - **Mission:** valid, 8.4 s: a one-page case study plus three feedback requests.

  Quality was judged by the developer reading the output, not by users.

## Deployment (main/personal, 2026-11-16)

- **Backup:** `player_2026-11-16_0602.dump` on OLE main. That dump was restored to a throwaway `player_qb_rc` database and upgraded 0011→0012 with the new source. Players, quests and XP rows were unchanged (2/2/0), and the copy was dropped afterwards.
- **Source snapshot:** `C:\Users\Oleve\Ascend.pre-questbuilder-20261116`.
- **Desktop-only changes reaching main:** before copying, OLE-only changes were checked. Files OLE listed as newer matched the desktop in content. The desktop-only changes that reach main are the public deploy's configurable base path and cookie names; their defaults keep main's `/`, `ps_refresh` and `ps_csrf`.
- **Rebuild and checks:** backend and web were rebuilt. Live checks after the rebuild:
  - schema 0012, with players, quests and XP rows unchanged;
  - `/ready` ready;
  - `/quest-builder` returns 401 without login;
  - the served bundle contains the builder screens.
- **Live Strata from the main backend:** the first match and flashcard replies were rejected by over-tight length limits. Strata's text was longer than the caps but on-topic: sleep, a "phone after lights-out" trigger. Limits were raised (persona 500, match 160, card back 400, battle prompt 300 and options 160, explanation 400). After that, match took 13.2 s and flashcards 14.7 s, both valid.
- **Tests after the change:** the quest builder, AI gateway and practice tests on `player_test` all pass (22).
- **Not tested:** no player account was used for testing, and no browser play-through was done.

## Browser play-test (2026-12-08, OLE main, real Strata)

Owner asked for it. A separate player, **Quest Builder Test**, was signed up on main; its login is in the git-ignored `e2e/questbuilder-test.local.env`. All four styles were built and played to the end (desktop width, flashcards at 375 px). The fixes below were deployed to OLE main the same day on the owner's go-ahead (no migration; backup `player_2026-12-08_2120.dump`, source snapshot `C:\Users\Oleve\Ascend.pre-playtest-fixes-20261208`). Re-checked live: a Health (Dormant) mission, built from saved answers plus a follow-up, was accepted by the test player and appeared in Today. A, public and demo are unchanged.

| Found | Fix |
| --- | --- |
| Accepted mission never appeared in Today (planner skips `source=ai` and Dormant lanes) and would expire at midnight | `planning.add_to_today`; accepted missions are treated like the player's own quests in replans and rollover |
| First request after a long idle: Strata needed over 37 s, the 25 s limit dropped the follow-ups, and the quest came out generic | Opening Quests/New quest wakes Strata in the background (at most once per 10 idle minutes per process); follow-up limit 60 s |
| Daily five after a battle ignored the shared 10 XP cap; a second battle the same day paid nothing even under the cap | One helper, `progression.practice_xp_left`, used by both; battle ledger key is now `battle:<build id>` |
| `/me/export` contained unanswered battle keys | Stripped, as for Daily five |
| Finished or rated builds still showed as "Ready" | Left out of the strip |
| "Use last answers" skipped the follow-ups | Continues to the follow-ups when fewer than five answers are saved |
| Battle questions too easy; correct option often in the same position | Stricter prompt; options shuffled on the server |
| Boss scrolled off screen, footer covered the game on phones, no replay button for Match, next card's answer visible during the flip | CSS and small component changes |

**Known limit:** harder questions raise the risk of a wrong key. In two live samples (10 questions), one keyed answer contradicted its own prompt.

## Not done

- A, public and demo stacks still run 0011 or older; each needs its own backup/migration path before getting this.
- Further Gist step types (drag-sort, fill-blank, type-answer) and H5P activities are not wired.
- Whether personas and quests feel niche to real players is unmeasured.
