# Activation correction: a route is not a quest

**Status:** urgent product correction; supersedes conflicting activation and scan-flow details until implemented.  
**Decision owner:** product.  
**Evidence:** first-player acceptance test, 2026-11-10 (six captured screens); current reward policy and activation catalogue reviewed read-only.

## The defect

The player was shown **“Name your next skill”**, started its timer, and then received **+10 XP** after twelve seconds despite the result being **not cleared**. The receipt also said that Career had real evidence.

That is invalid progression. Naming, choosing, scanning, uploading, saving, confirming, or starting a timer is preparation. It is not a Career action, evidence, or a basis for XP.

### Verified cause

The current `activation.career` mission is the planning prompt “Name your next skill.” The reward policy gives `honest_attempt_xp` (currently 10) to *every started quest* with outcome `not_cleared`. The first-player screen therefore follows the implementation, but the implementation conflicts with `REQ-UX-004` and this product decision.

The only observed duration is **00:12** at the time of the capture. It is not evidence that the player performed a meaningful activity, and it must not be represented as time spent toward Career.

## Release-blocking rules

1. Retire `activation.career` / “Name your next skill” immediately. Do not replace it with another planning, naming, click, or setup task.
2. A scan, upload, selection, free-text answer, route preview, consent acknowledgement, or timer start earns **0 XP**, advances no skill, and creates no lane evidence.
3. A quest with `not_cleared` earns **0 XP** unless a future, explicitly approved policy identifies independently verified real-world evidence. The generic “started” reward is removed.
4. Level 2 requires one completed, policy-accepted real micro-quest. A Career candidate must result in a concrete action such as revising one CV bullet, completing a timed interview response, shipping a small portfolio change, or practising a defined skill exercise.
5. The existing erroneous +10 XP must be corrected through an auditable reversal/adjustment ledger entry; history must not be deleted. The receipt should explain that a setup action was incorrectly rewarded and no longer affects progression.

## First-screen correction

The player’s status/radar panel is the home state. It must plainly show the five core lanes, current focus, and the one next unlock—not an unexplained quest timer.

For an unscanned focused lane, render a single prominent action card below its lane summary:

| Lane | Primary card | Promise |
| --- | --- | --- |
| Career | **Scan your Career** | Unlock a focused route and a first useful mission. |
| Workout | **Scan your Body** | Unlock a safe first workout route. |

Cards are buttons, not bare hyperlinks. Only show the card relevant to the current focus; a secondary lane can appear after the first route exists. “Body scan” is product language, not a medical diagnosis or claim of physical assessment.

## Career scan: one small decision, then action

The wide career taxonomy, duplicated free-text fields, route confirmations, and optional AI checkbox are removed from the entry flow. They are advanced editing surfaces, available only after the player has an initial route.

The entry screen contains only:

1. **Upload CV** — optional; the direct upload action is the only source action on this screen. It has an obvious “Skip for now” path.
2. **What would help most right now?** — choose one: **Prepare for interviews**, **Learn a skill**, **Build a portfolio**, or **Find / switch a job**.
3. **Anything important to include?** — one optional, autosaved field.

Once the player has selected an outcome (with or without a CV), the AI Director begins drafting the route by default. The result streams into the same flow as a short explanation and one recommended first real action. It may use a deterministic fallback when unavailable, but it never makes the player choose between “AI route” and “start route.”

The detailed path map (frontend, backend, cloud, data, AI, product, and so on) is deferred until the player chooses **Explore paths** from their established Career route. It is not a gate to first value.

## Workout scan

Workout follows the same structure: the primary card launches the scan; tap-first sport/goal selections and a lightweight safety check lead to one safe real action. It does not award XP for scan completion. Injury, condition, and health information remain private constraints, not achievement evidence.

## Consent and data-use behavior

At account initialization, show one concise, dismissible **planning data notice**: Ascend uses approved profile answers to build and revise the player’s routes; controls live in Settings. Normal structured answers then feed the AI Director by default. Remove the per-note checkbox (“Use this note when the AI Director drafts my route”).

This is not blanket consent for sensitive or new external sources. A CV upload, linked source, or sensitive health constraint gets a short, contextual explanation at the action that supplies it, with a clear skip/removal path. Do not show cookie-style banners or repeat consent questions during ordinary route use. See [DOMAIN_SCANS](DOMAIN_SCANS.md) and [DOMAIN_SCAN_CONTRACT](../data/DOMAIN_SCAN_CONTRACT.md).

## Acceptance checks

- Starting then abandoning any setup/meta task yields 0 XP, 0 lane evidence, and no level movement.
- “Not cleared” has 0 XP under the ordinary reward policy.
- The first Career focus screen has one `Scan your Career` card; no two scan hyperlinks appear in the completion receipt.
- The initial Career scan has at most one upload action, four outcome choices, and one optional text field; it has no taxonomy grid, duplicate text field, confirmation page, or AI-use checkbox.
- Selecting an outcome triggers the AI Director or deterministic fallback automatically and produces one actionable, real mission.
- The activity ledger records route generation and its inputs separately from quest attempts so analytics cannot mistake setup for meaningful engagement.

## Required traceability update

Before release, implementation must add tests covering the acceptance checks above and update `REQ-UX-004`, scan requirements, API documentation, telemetry contract, and the November decision log. This document is the authority where they conflict.
