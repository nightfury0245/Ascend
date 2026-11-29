# Local Strata evaluation

JITAI timing/type experiment: `python tools/evaluate_jitai.py --output ../output/jitai-evaluation/NEW_RUN` runs 28 contexts through context-aware Strata and a protected fixed-rule policy. It saves all contexts, requests, raw outputs and served decisions. See `docs/research/JITAI_RESEARCH_AND_LOCAL_TRIAL_2026-11-14.md` from the repository root. This is not an RL training or human-efficacy test.

Run from `E:\Gigs\Couch\Ascend\backend` with the existing virtual environment and Strata listening on `127.0.0.1:8080`. These tools use synthetic inputs and never connect to the app database or write player state.

```powershell
# 64 paired Career calls, 8 goal calls, 4 streaming calls
.\.venv\Scripts\python.exe tools/evaluate_strata.py --output ../output/strata-evaluation/RUN

# Matched learning-skill subset, explicit no-thinking treatment, one-quest experimental prompt
.\.venv\Scripts\python.exe tools/evaluate_strata.py --output ../output/strata-evaluation/FAST_RUN --offset 8 --limit 8 --variants baseline,director_v3 --reasoning-budget 0 --no-thinking --skip-goals --streams 2 --stream-without-format

# Full compact-prompt matrix
.\.venv\Scripts\python.exe tools/evaluate_strata.py --output ../output/strata-evaluation/V3_FULL --variants director_v3 --reasoning-budget 0 --no-thinking --skip-goals --streams 0

# Identical warm-repeat inputs (cache probe, not new-user performance)
.\.venv\Scripts\python.exe tools/evaluate_strata.py --output ../output/strata-evaluation/WARM_RUN --offset 8 --limit 1 --variants baseline,baseline,baseline --reasoning-budget 0 --no-thinking --skip-goals --streams 0

# Deterministic planner, reward preview, progression and validator probes
.\.venv\Scripts\python.exe tools/evaluate_loop.py --output ../output/strata-evaluation/RUN/loop-probes.json

# After a run finishes: source fingerprints and readable rejection reasons
.\.venv\Scripts\python.exe tools/review_strata.py ../output/strata-evaluation/RUN
```

Each run writes `index.html`, `summary.json` and one JSON per request. The full prompts, inputs, raw responses, returned reasoning, served application routes, timing and token usage are retained. Authorization headers are excluded. All experimental prompts and per-request settings are in the transcripts; no application prompt or Strata preset is changed.

`--reasoning-budget 0` alone does not reliably disable thinking across providers. The separate `--no-thinking` treatment explicitly sends `chat_template_kwargs.enable_thinking=false` to this Strata server. Verify the returned reasoning and stream events before attributing an improvement to that treatment.

Review flags are prompts for human inspection, not a psychological score. Treat accepted JSON, task usefulness, and measured human engagement as separate results. For a live service with credentials, extend the harness to read its key from the environment; do not paste keys into the scripts or reports.

## Integrated app trial

`python -m tools.evaluate_integrated_support --output ../output/integrated-support/NEW_RUN` exercises the real scan/accept/support/reward API with local Strata. First migrate a fresh disposable database whose name starts with `support_eval`; set `DATABASE_URL` to that database and enable the local AI settings. The script refuses another database name or an account that already exists. It creates only a synthetic account, archives API/model inputs/outputs without auth headers, and records synthetic completion explicitly. It does not touch production or establish human efficacy.

Use `evaluate_strata.py --case CASE_ID` (repeat the option for more cases) for targeted regressions. Current integrated results are in `docs/research/ADAPTIVE_SUPPORT_INTEGRATION_RESULTS_2026-11-14.md` at the repository root. Older experimental runs remain point-in-time evidence; their acceptance rates do not describe later code.
