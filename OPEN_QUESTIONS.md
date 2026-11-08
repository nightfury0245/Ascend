# Open questions

Updated 8 Nov 2026 (MVP complete). Phase 1 questions Q1–Q5 are resolved by your approval (see DECISIONS D48–D49). None of the questions below blocks current work.

| ID | Question | Why it matters | My recommendation |
|---|---|---|---|
| Q6 | **Visual direction:** confirm A (Holo) with B's calmer metadata? | Sets every production screen | Yes, as assumed in D48 |
| Q8 | **Product name** shown in the website header and browser tab | Branding | "The System" until you choose |
| Q11 | **Second lock:** add Cloudflare Access (email one-time PIN) in front of the site? | Personal data sits behind one password otherwise | Yes: free, and no code needed |
| Q13 | **Starting data:** start clean through onboarding, or import the prototype's sample career data? | First-run experience | Start clean; enter your real goals in onboarding (that's how it's built) |
| Q14 | **What next after a week of use:** iPhone app, wall display, or tuning the MVP? | Next phase scope | Use it for a week first, then decide from what you actually miss |

## Resolved 8 Nov 2026
- **Q9 Server OS:** Linux (D53).
- **Q10 Tunnel:** `cloudflared` already runs on the server host; compose won't include it (D54).
- **Q12 Version control:** local git repository on your machine, no remote for now (D55).
