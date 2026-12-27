"""Real Strata -> scan -> accept -> support -> reward through the app API, in a fresh disposable DB.

Set DATABASE_URL to a dedicated database named support_eval*. Migrate it first. No human outcome is simulated as evidence.
"""
import argparse
import base64
import html
import json
import logging
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

from app.ai import gateway
from app.core.config import get_settings
from app.main import app
from tools.evaluate_strata import cases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    for name in ("http", "httpx"):
        logging.getLogger(name).setLevel(logging.WARNING)
    settings = get_settings()
    if not (make_url(settings.database_url).database or "").startswith("support_eval"):
        raise SystemExit("Use a fresh disposable database named support_eval*. Nothing was changed.")
    if not settings.ai_enabled:
        raise SystemExit("Enable the local Strata gateway for this evaluation.")
    args.output.mkdir(parents=True, exist_ok=True)
    records, model_calls, timings = [], [], []
    metadata = {"started_utc": datetime.now(timezone.utc).isoformat(), "synthetic": True,
                "scope": "API integration and contract checks, not human motivation or efficacy", "model": settings.ai_model}
    real_post = httpx.post

    def capture(url, **kwargs):
        started = time.perf_counter()
        response = real_post(url, **kwargs)
        model_calls.append({"url": url, "input": kwargs["json"], "http_status": response.status_code,
                            "raw_output": response.json(), "seconds": round(time.perf_counter() - started, 3)})
        return response

    def save():
        report = {"metadata": metadata, "records": records, "model_calls": model_calls,
                  "summary": {"cases": len(records), "strata_calls": len(model_calls),
                              "support_requests": len(timings), "support_median_ms": round(statistics.median(timings), 2) if timings else None,
                              "support_max_ms": round(max(timings), 2) if timings else None}}
        (args.output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        sections = "".join(f"<details><summary>{html.escape(r['case']['id'])}</summary><pre>{html.escape(json.dumps(r, indent=2))}</pre></details>" for r in records)
        (args.output / "index.html").write_text('<!doctype html><meta charset="utf-8"><title>Ascend integrated support evaluation</title>'
            '<style>body{max-width:1000px;margin:32px auto;padding:16px;background:#09121c;color:#deedf5;font:16px system-ui}pre{white-space:pre-wrap;overflow-wrap:anywhere}summary{padding:16px;cursor:pointer}a{color:#50d9ef}</style>'
            '<h1>Integrated Strata and adaptive support</h1><p>Synthetic accounts and self-reports. No measured dopamine, retention or human benefit.</p><a href="report.json">All API inputs, outputs and raw Strata calls</a>'
            f'<pre>{html.escape(json.dumps(report["summary"], indent=2))}</pre>{sections}', encoding="utf-8")

    with TestClient(app) as client, patch.object(gateway.httpx, "post", capture):
        if not client.get("/api/v1/auth/status").json()["setup_required"]:
            raise SystemExit("Evaluation database already has an account; choose a fresh database.")
        auth = client.post("/api/v1/auth/setup", json={"email": "integrated-eval@example.com", "password": "synthetic-evaluation-passphrase",
            "display_name": "Synthetic integration account", "timezone": "Asia/Kolkata"})
        auth.raise_for_status()
        headers = {"Authorization": f"Bearer {auth.json()['access_token']}"}

        def call(method, path, body=None, **extra):
            started = time.perf_counter()
            response = client.request(method, "/api/v1" + path, json=body, headers={**headers, **extra})
            elapsed = (time.perf_counter() - started) * 1000
            response.raise_for_status()
            return {"method": method, "path": path, "input": body, "output": response.json(), "milliseconds": round(elapsed, 2)}

        capacity = {"weekday_minutes": 30, "weekend_minutes": 30, "wake_time": "07:00", "sleep_time": "23:00", "preferred_window": "any"}
        call("POST", "/onboarding/complete", {"display_name": "Synthetic integration account", "timezone": "Asia/Kolkata",
            "north_star": {"statement": "Practise useful skills.", "values": ["Craft"]},
            "priorities": {"work": "focus", "money": "dormant", "relationships": "dormant", "body": "dormant", "mind": "dormant", "learning": "dormant"},
            "capacity": capacity})
        matrix = cases()
        for index in (0, 3, 5, 8, 10, 11, 13, 15, 16, 20, 24, 28):
            case = matrix[index]
            trace = []
            trace.append(call("PUT", "/capacity", capacity | {"weekday_minutes": case["minutes"], "weekend_minutes": case["minutes"]}))
            view = call("GET", "/scans/work")["output"]
            if view.get("cv"):
                trace.append(call("DELETE", "/scans/work/cv"))
            snapshot = case["snapshot"]
            if snapshot.get("cv_skills"):
                trace.append(call("POST", "/scans/work/cv", {"filename": "synthetic-skills.txt", "content_base64": base64.b64encode(" ".join(snapshot["cv_skills"]).encode()).decode()}))
            draft = {k: v for k, v in snapshot.items() if k in ("outcome", "path", "skills", "note")}
            trace.append(call("PUT", "/scans/work", {"revision": view["revision"], "data": draft}))
            trace.append(call("POST", "/scans/work/route"))
            route = trace[-1]["output"]
            assert all(q["minutes"] <= case["minutes"] for q in route["quests"])
            trace.append(call("POST", "/scans/work/accept", {"proposal_id": route["id"]}))
            qid = trace[-1]["output"]["accepted"]["quest_ids"][0]
            before = call("GET", "/status")["output"]["player"]["xp"]["total"]
            for trigger, minutes in (("entry", case["minutes"]), ("smaller", 2), ("stuck", 5), ("entry", 0)):
                trace.append(call("POST", f"/quests/{qid}/support", {"trigger": trigger, "available_minutes": minutes, "budget_source": "user_input"}))
                support = trace[-1]["output"]
                timings.append(trace[-1]["milliseconds"])
                assert support["minutes"] <= minutes and not support["awards_xp"]
                assert minutes != 0 or support["action"] == "none"
            assert call("GET", "/status")["output"]["player"]["xp"]["total"] == before
            if not records:
                trace.append(call("POST", f"/quests/{qid}/start"))
                trace.append(call("POST", f"/quests/{qid}/complete", {"outcome": "cleared", "actual_minutes": 1,
                    "feel": "right", "engagement": 3, "feel_explicit": False, "engagement_explicit": False}))
                assert trace[-1]["output"]["progress"]["player"]["level"]["after"] == 2
                assert trace[-1]["output"]["daily_clear"] is False
                trace.append(call("POST", "/activation/finish"))
                assert trace[-1]["output"]["stage"] == "activated"
            trace.append(call("GET", f"/quests/{qid}/support"))
            assert len(trace[-1]["output"]) == 4
            records.append({"case": case, "trace": trace})
            save()
            print(json.dumps({"case": case["id"], "served_source": route["source"], "checks": "passed"}), flush=True)
        records.append({"case": {"id": "observed-journey-summary"}, "trace": [call("GET", "/interactions/summary")]})
    metadata["finished_utc"] = datetime.now(timezone.utc).isoformat()
    save()


if __name__ == "__main__":
    main()
