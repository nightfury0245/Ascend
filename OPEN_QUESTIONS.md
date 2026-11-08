# Open questions

Updated 8 Nov 2026 (MVP build). Phase 1 questions Q1–Q5 are resolved by your approval (see DECISIONS D48–D49). None of the questions below blocks current work.

| ID | Question | Why it matters | My recommendation |
|---|---|---|---|
| Q6 | **Visual direction:** confirm A (Holo) with B's calmer metadata? | Sets every production screen | Yes, as assumed in D48 |
| Q8 | **Product name** shown in the website header and browser tab | Branding | "The System" until you choose |
| Q9 | **Server laptop OS:** Windows with Docker Desktop, or Linux? | Changes the deployment runbook and backup scheduling | Linux (Ubuntu Server) if the laptop is dedicated: lighter, more reliable for 24/7 |
| Q10 | **Tunnel:** does `cloudflared` already run on the host, or should Docker Compose run it? | Decides one compose service | Keep your existing host tunnel; point it at `localhost:8080` |
| Q11 | **Second lock:** add Cloudflare Access (email one-time PIN) in front of the site? | Personal data sits behind one password otherwise | Yes: free, and no code needed |
| Q12 | **Version control:** create a private GitHub repo for this project? | History, safe rollbacks, `git pull` deploys on the server | Yes; connect GitHub in Claude settings and I'll set it up |
| Q13 | **Starting data:** start clean through onboarding, or import the prototype's sample career data? | First-run experience | Start clean; enter your real goals in onboarding |
