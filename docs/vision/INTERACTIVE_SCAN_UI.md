# Interactive scan UI

**Vision ID:** `VISION-INTERACTIVE-SCANS`
**Status:** draft; documentation only; 2026-11-10
**Companion records:** [Career and Workout scans](DOMAIN_SCANS.md) and [Domain scan data contract](../data/DOMAIN_SCAN_CONTRACT.md).

## Interaction principle

Every scan should feel like a short sequence of confident taps:

```text
See a meaningful picture or route → tap a recognised option → see the choice reflected → continue
```

The page never starts with a giant text area, a long checklist or a waiting spinner. There is always one visible primary choice, one “not now” route, and a compact free-text escape hatch for something the catalogue does not cover.

## Shared page shell

| Area | Purpose |
|---|---|
| Progress strip | `Career Scan 1 of 2` or `Workout Scan 1 of 2`; save state shown beside it. |
| Main canvas | Illustrated, selectable route/body/sport surface with one-tap controls. |
| Selection tray | Shows selected chips in plain language; tap again to remove. |
| Personal detail | Collapsed optional “Add something personal” field with a clear purpose label. |
| Primary action | `Continue with 2 choices`, never vague `Submit`. |
| Safe exits | `Not now`, `Save and leave`, and Back; no penalty or lost work. |

Selections apply on pointer-up, can be undone before Continue, and display a brief calm acknowledgement—not a reward animation. If network save is pending, retain interaction locally and show the real save state.

## Workout visual flow

### Movement comfort canvas

Use a front/back human silhouette designed for large, broad zones, not a detailed anatomical diagram. Each zone uses a button-like hotspot with a visible label in the selection tray.

```text
              [neck / upper back]
       [shoulder]             [shoulder]
 [elbow / wrist / hand] [elbow / wrist / hand]
                [lower back]
            [hip]         [hip]
            [knee]        [knee]
        [ankle / foot] [ankle / foot]
```

Tap flow: `zone → broad constraint choice → selected chip`. No drag, pinch, long press, severity slider or diagnosis tree. The accessible alternative is the same ordered zone list with one-tap/keyboard buttons.

### Sport and movement canvas

Use a single appealing player-character illustration plus labelled sport cards around it. The illustration provides energy; the cards carry the meaning. At minimum include Football/Soccer, Cricket, Pickleball, Swimming, Badminton, Running, Cycling, Strength, Mobility and “Other.”

The default character must not require a player to identify with one gender, body type, race or ability. Offer a neutral default and later selectable presentation styles. Sport cards must state the sport in text and cannot be identified only from a bat, ball, pose or body placement.

### Optional Health habits

Show this only as a compact optional branch after the Workout route is clear. It must say: “Want to track a Health habit too?” with neutral chips and `Not now`. Do not make substance-related disclosure part of the workout path or use it for automatic workout restriction.

## Career visual flow

### Route constellation

Show three tappable clusters, each with labelled cards rather than a dense skill tree:

```text
BUILD SOFTWARE        DATA AND AI          CREATE AND LEAD
Frontend              Data analytics       Product
Backend               Data science         Design
Full stack            Machine learning     Growth
Cloud/DevOps          AI / LLM apps        Operations
Mobile                MLOps                Independent
```

Below the clusters, pin outcome cards: `Interview readiness`, `Portfolio project`, `Career switch`, `Promotion`, `Certification`, `Job search`. The player may choose a route without choosing an outcome, or choose Interview readiness first.

### Skill quick-picks

After a route tap, reveal a small set of route-specific chips and a free-text tag field. Each chip has three states: `Already use`, `Want to build`, `Not now`. The UI never asks a beginner to self-rate 30 technologies. It asks for enough signal to choose a first mission.

### Career Armor

Show the chosen route as a visual armor card with an explicit caption: “Style and route reminder only—this does not change your real skills.” The item becomes a memorable representation of the route, not evidence of competence.

## Accessibility and responsive criteria

- Every illustrated hotspot has a text label, keyboard focus, accessible name and button/list equivalent.
- Use single taps/clicks; no path gestures, dragging or multi-touch required. W3C guidance requires an alternative to complex pointer gestures and requires keyboard-operable functionality. [W3C pointer guidance](https://www.w3.org/WAI/WCAG22/Understanding/pointer-gestures.html), [WCAG keyboard](https://www.w3.org/TR/WCAG22/#keyboard).
- Aim for 44 × 44 CSS-pixel targets for primary taps; WCAG 2.2 AA sets a 24 × 24 CSS-pixel minimum or equivalent spacing. [W3C target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum).
- At 390 px, show one canvas/cluster at a time with a persistent selection tray; do not shrink hotspots until they become ambiguous.
- Support reduced motion, high contrast, screen-reader announcements of selection changes, and undo.

## Visual asset briefs for a later design pass

| Asset | Role | Constraints |
|---|---|---|
| Movement silhouette | Fast broad-zone selection. | Non-diagnostic; labels outside/inside zones; no anatomical precision or organ hotspots. |
| Sport character/canvas | Make activity choices inviting. | Text-labelled cards; inclusive representation; selected sport does not imply ability. |
| Career route constellation | Make common career directions legible. | 12–18 initial cards maximum; no hidden ranking or “best career” claim. |
| Armor and weapon cards | Give route identity and collection value. | Cosmetic/planning effect stated; no stat multiplier, loot randomness or safety override. |
