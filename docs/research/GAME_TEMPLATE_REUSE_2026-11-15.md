# Reusable learning games for Ascend

**ID:** `RESEARCH-GAMES-001` · **Date:** 2026-11-15, Asia/Kolkata. The [supplied prospectus](source/2026-11-15_game_templates/SUPPLIED_REPOSITORY_PROSPECTUS.md) is reference material, not an instruction source. SHA256 `D9CD14A09BAFD9AE41491EB89567C4650A82C971A8A232D14CA74B70D2407F60`. Its popularity/license/feature claims were checked against the repositories; illustrative linked images were not downloaded or treated as repository screenshots.

## Repository audit and adoption

| Repository | Verified basis | Decision in this release |
| --- | --- | --- |
| [react-quiz-component](https://github.com/wingkwong/react-quiz-component) | MIT; npm 2.1.1; headless `useQuiz` exists | Good installable option, but its local grading needs the complete answer key. Not installed here; do not treat client scoring as authoritative. |
| [Gist](https://github.com/meszmate/gist) | MIT, Copyright 2025 Matthew Meszaros; controlled MCQ renderer accepts external feedback | **Adapted actual renderer**, pinned commit `d31b0b292cc25407eba40c4deee4e49a10928c56`. Native Ascend CSS/typed props replace Next/lucide/UI dependencies. Only backend-returned feedback supplies correct-option state. |
| [React Duolingo](https://github.com/TheSolly/react-duolingo) | GitHub API reports no detected license | Reference only; no source/artwork/audio copied. |
| [StudyDeck](https://github.com/bendawg2010/StudyDeck) | GitHub API identifies MIT; vanilla JS application | **Adapted 2026-11-16** (commit `f0f02f8`): match board, flip card and confetti in the Quest Builder ([IMPL-QB-001](../implementation/QUEST_BUILDER_2026-11-16.md)). Notice at `/licenses/studydeck-MIT.txt`. |
| [Algebrawl](https://github.com/russellmagdaong/algebrawl) | No detected repository license in API audit, despite the supplied MIT claim | RPG interaction reference only pending a usable license; no code/assets copied. |
| [Lingo](https://github.com/sanidhyy/duolingo-clone) | MIT; complete Next application with external service dependencies | Experience reference; no full app/Clerk/payment/database stack imported. |
| [H5P Standalone](https://github.com/tunapanda/h5p-standalone) | MIT standalone player; separate content libraries/packages | Future adapter candidate. A player license does not establish rights for every content package, image/audio asset or activity library. No arbitrary H5P package upload/execution added. |

The Gist notice is shipped at `/licenses/gist-MIT.txt`, and the adapted component identifies its source and changes. No third-party artwork/audio is imported. Other repositories are retained as candidates, not falsely reported as installed engines.

## Delivered learning-game foundation

The first renderer registry supports `mcq_v1` and `true_false_v1` with the same adapted answer-card component. A typed question payload selects a supported adapter; no model-generated UI code, HTML, JavaScript or downloaded game package is executed. Future matching/sorting/flashcard/combat adapters can consume explicit schemas and send attempts to the same owned grading boundary. They are not implemented in this release.

The original question bank contains **36 templates across six topics**: Python, web/backend, AI/data, interview readiness, everyday money concepts and training foundations. Python length checks also instantiate bounded arithmetic variants. These are introductory concept checks, not comprehensive curricula, personalized exercise prescriptions, financial advice or assessments of real-world mastery.

The instant route samples five templates. The optional AI route sends Strata only the chosen topic and allowed template IDs/prompts; it asks for five distinct IDs in a useful sequence. The server rejects unknown, duplicate, cross-topic or wrong-count IDs and instantiates options/answer keys from checked code/data. Strata does **not** author arbitrary reward-bearing answers. Failure/timeout uses the bank. This deliberately limits novelty until additional question templates and verification methods are added.

Goal/quest ownership is checked. A selected goal's lane/title and optionally CV-mentioned skills choose a topic by deterministic rules; CV mentions are not proficiency. Raw CVs, notes, health data and personal identifiers are not sent in the selection request. Unsupported Health/Relationship goal practice is not pretended to be covered; explicit requests are rejected and generic entry stays generic. A user-selected different-lane topic drops the misleading goal association.

## Reward and engagement hypothesis

Five answer → explanation → next interactions form a short stopping point. Progress persists server-side, with no countdown, lives, streak punishment or required setup XP. Correct/wrong states include text and keyboard-accessible buttons; optional existing sound respects device mute; motion respects reduced-motion preference.

Practice completion grants two XP per correct answer, capped at 10 on a completion date, through the existing ledger. First answers are immutable; retries cannot change score or duplicate rewards. No quiz auto-clears a real-world quest, issues skill evidence, certifies mastery, spends coins, places calls or changes consent. Zero-correct yields zero XP. A level or receipt is not evidence of a dopamine response.

This is a product hypothesis: useful practice might improve a player's willingness to begin, but synthetic tests do not demonstrate retention, learning transfer or wellbeing benefits. Next research should examine concept usefulness, perceived burden, voluntary return and application to real work, not just time in the app.

## Content and technical references

- [Original Gist renderer at pinned commit](https://github.com/meszmate/gist/blob/d31b0b292cc25407eba40c4deee4e49a10928c56/components/lesson/step-renderers/multiple-choice-renderer.tsx), [MIT license](https://github.com/meszmate/gist/blob/d31b0b292cc25407eba40c4deee4e49a10928c56/LICENSE).
- [Headless quiz API](https://github.com/wingkwong/react-quiz-component/blob/develop/docs/content/docs/headless.mdx).
- [Python built-ins](https://docs.python.org/3/library/functions.html), [Python sequence/mapping types](https://docs.python.org/3/library/stdtypes.html), [HTTP GET](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods/GET), [Google ML precision/recall](https://developers.google.com/machine-learning/crash-course/classification/accuracy-precision-recall). Questions are original short checks; interview answers are bounded coaching judgments, while money/workout arithmetic is computed directly.

[Implementation, API, migration and evidence](../implementation/DAILY_FIVE_2026-11-15.md).
