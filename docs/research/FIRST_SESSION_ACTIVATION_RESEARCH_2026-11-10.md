# First session activation research

**Research ID:** `RESEARCH-FIRST-SESSION-2026-11-10`  
**Status:** completed research input; does not itself authorize product changes  
**Question:** What should Couch Life borrow from current gamified-product onboarding to make the first authenticated screen understandable and action-oriented?

## Current market signals

| Source | Observed pattern | Useful Couch Life interpretation | Do not copy |
|---|---|---|---|
| [Habitica](https://habitica.com/) | It tells prospective players to check off tasks, gain experience, level an avatar and unlock gear. | Make real task completion visibly produce a clear receipt and a meaningful next unlock. | Punitive health loss, social pressure and broad task-system complexity before first value. |
| [Habitica features](https://habitica.com/static/features) | Task completion is linked to XP, Gold and equipment. | Keep action, reward and inventory relationship explicit. | Surprise rewards as an engagement trap; opaque reward formulas. |
| [Duolingo course flow](https://blog.duolingo.com/add-new-course/) | Course/level selection hands the learner directly into a first lesson. | After lane selection, route directly to one first mission instead of a dashboard. | Pretending all life goals have a standardized lesson sequence. |
| [Duolingo streak explanation](https://www.duolingo.com/help/what-is-a-streak) | The product uses a daily completion streak and reminders. | A completion marker can provide continuity after the first action. | Streak loss, late-night pressure, purchasable protection, or treating rest as failure. |
| [Google Analytics event guidance](https://support.google.com/analytics/answer/9322688) | Events represent specific interactions/occurrences; named event parameters support reporting. | Define an intentional event taxonomy before implementation. | Collecting undefined “everything” and trying to infer intent later. |
| [Contentsquare interaction collection](https://docs.contentsquare.com/en/web/product-analytics/) | Products can collect click/tap/change/submit events with contextual properties. | Capture CTA impressions and intentional activation events with a versioned context. | Raw element hierarchies, unlimited automatic capture, or sensitive text capture by default. |

## Conclusion

The most relevant common pattern is not “dopamine” as a standalone mechanic. It is a short, legible loop:

```text
make one bounded choice → take one obvious action → receive a truthful result → see the next available action
```

For Couch Life, the result must be tied to a real-world action and explainable ledger entry. The first screen should therefore optimize for **time to first meaningful action**, **time to first understood reward**, and **ability to recover/change plan**—not raw tap count or session duration.

## Research limits

- Competitor pages describe product positioning, not causal proof that a specific onboarding mechanic will work for Couch Life.
- Duolingo and Habitica serve different domains and have different incentive models; they are pattern references, not templates.
- Market and product-feature claims can change. Re-check sources before a launch decision.
- Activation design must be tested through controlled cohorts and qualitative first-session sessions, not declared successful from visual polish alone.

## Experiment recommendations

| Experiment | Comparison | Primary success evidence | Guardrail |
|---|---|---|---|
| Direct mission vs dashboard | New player sees Act I primary CTA vs current status dashboard. | Opened primary quest and honest outcome recorded in first session. | No increase in immediate exits, tutorial skips or regret feedback. |
| Lane-linked explanation | Visible mission-to-pentagon link vs no link. | Player can correctly state which lane the mission serves in a five-minute usability test. | No added completion time or cognitive overload. |
| Starter-tool unlock | Transparent planning/cosmetic unlock vs no starter tool. | Next-session return and reported understanding of what unlocked. | No false belief that a setup click created real progress. |
| Recovery-first copy | Explicit defer/change-lane path vs absent fallback. | Honest defer/partial use plus later re-engagement. | Do not increase shame, forced notifications or streak anxiety. |

The event definitions and deterministic rollups required to run these experiments are in [INTERACTION_TELEMETRY_CONTRACT.md](../data/INTERACTION_TELEMETRY_CONTRACT.md).
