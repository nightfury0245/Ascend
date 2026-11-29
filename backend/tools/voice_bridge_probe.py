"""Synthetic fast/deep reasoning probe, run inside OLE's backend. Does not dial or change player data."""
import argparse
import json
import time
from pathlib import Path

import httpx

from app.core.config import get_settings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    s = get_settings()
    if not s.ai_base_url or not s.ai_model:
        raise SystemExit("Strata bridge is not configured")
    records = []
    for mode, thinking, budget in (("fast", False, 0), ("deep", True, 384)):
        body = {"model": s.ai_model, "temperature": 0,
            "messages": [
                {"role": "system", "content": "Reply with JSON only: {action,minutes,steps,rationale}. "
                 "Offer one concrete in-app support step within the available time. This synthetic probe "
                 "cannot authorize phone calls or change quests, XP or any player state."},
                {"role": "user", "content": json.dumps({"synthetic": True, "task": "Draft one result-focused CV bullet in private notes",
                    "available_minutes": 2, "energy": "unknown", "explicit_recent_engagement": [1, 1]})}],
            "max_tokens": 512 + budget, "chat_template_kwargs": {"enable_thinking": thinking},
            "response_format": {"type": "json_object"}}
        if budget:
            body["reasoning_budget_tokens"] = budget
        started = time.perf_counter()
        response = httpx.post(s.ai_base_url.rstrip("/") + "/chat/completions", json=body, timeout=45,
                              headers={"Authorization": f"Bearer {s.ai_api_key}"} if s.ai_api_key else {})
        response.raise_for_status()
        raw = response.json()
        text = raw["choices"][0]["message"].get("content", "")
        try:
            proposal = json.loads(text)
            fits = isinstance(proposal, dict) and type(proposal.get("minutes")) is int and 0 <= proposal["minutes"] <= 2
        except (ValueError, TypeError):
            fits = False
        record = {"mode": mode, "synthetic": True, "input": body, "raw_output": raw,
                  "elapsed_seconds": round(time.perf_counter() - started, 3), "basic_budget_check": fits,
                  "side_effects": "none; model proposal not executed or spoken"}
        records.append(record)
        args.output.write_text(json.dumps(records, indent=2), encoding="utf-8")
        print(json.dumps({"mode": mode, "seconds": record["elapsed_seconds"], "budget_check": fits}), flush=True)


if __name__ == "__main__":
    main()
