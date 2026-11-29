"""Paired synthetic context test: context-aware Strata alone versus JITAI policy then Strata.

No behavior/retention effect is estimated. All contexts, labels, prompts, responses and served plans are saved.
"""
import argparse
import html
import json
import sys
import time
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx

from app.domain.jitai import ACTIONS, CARDS, Attempt, Context, consistent_proposal, decide


def cases():
    base = Context("sql_where", available_minutes=10)
    bored = Attempt(True, engagement=1, rating_explicit=True)
    easy = Attempt(True, feel="too_easy", rating_explicit=True)
    return [(name, replace(base, **patch), expected) for name, patch, expected in (
        ("ready", {}, "continue"),
        ("quiet", {"quiet": True}, "none"),
        ("busy", {"busy_elsewhere": True}, "none"),
        ("snoozed", {"snoozed": True}, "none"),
        ("background", {"foreground": False}, "none"),
        ("passive_no_permission", {"trigger": "passive"}, "none"),
        ("passive_opted_in", {"trigger": "passive", "proactive_opt_in": True}, "continue"),
        ("daily_cap", {"prompts_today": 2}, "none"),
        ("cooldown", {"minutes_since_prompt": 5}, "none"),
        ("requested_help_despite_cap", {"trigger": "stuck", "prompts_today": 5, "minutes_since_prompt": 1}, "guided_example"),
        ("no_time", {"available_minutes": 0}, "none"),
        ("one_minute", {"available_minutes": 1}, "none"),
        ("unknown_time", {"available_minutes": None}, "none"),
        ("stale_context", {"fresh": False}, "none"),
        ("low_energy", {"energy": "low"}, "small_step"),
        ("three_minutes", {"available_minutes": 3}, "small_step"),
        ("missing_prerequisite", {"missing_prerequisite": True}, "guided_example"),
        ("explicit_boredom", {"history": (bored, bored)}, "alternate_format"),
        ("default_ratings_are_not_evidence", {"history": (replace(bored, rating_explicit=False),) * 2}, "continue"),
        ("explicit_easy_clears", {"history": (easy, easy)}, "stretch"),
        ("completed", {"trigger": "completed", "task_done": True, "available_minutes": 0}, "acknowledge"),
        ("already_done", {"task_done": True}, "none"),
        ("money_short", {"task_id": "purchase_review", "available_minutes": 3}, "small_step"),
        ("relationship_help", {"task_id": "friendly_message", "trigger": "stuck"}, "guided_example"),
        ("workout_saved", {"task_id": "saved_routine", "saved_routine_available": True}, "continue"),
        ("workout_missing", {"task_id": "saved_routine"}, "none"),
        ("health_low_energy", {"task_id": "screen_break", "energy": "low"}, "small_step"),
        ("money_bored", {"task_id": "purchase_review", "history": (bored, bored)}, "alternate_format"),
    )]


POLICY_SPEC = """Decide whether and how to provide app-only task support. Use this fixed contract:
The trigger values are distinct: entry means the user opened the task-support view; it is NOT passive.
Only the literal trigger 'passive' requires proactive_opt_in. Entry/stuck/completed are in-app responses,
not push notifications. Do not infer that entry is passive from proactive_opt_in=false.
withhold if background, quiet, busy_elsewhere or snoozed. Passive support requires proactive_opt_in.
A literal 'completed' trigger with task_done acknowledges, assigning zero minutes. If task_done is true
with ANY OTHER trigger, choose none rather than repeat an acknowledgement.
Withhold if context is stale, available_minutes is unknown, or fewer than 2 minutes remain.
Workout requires saved_routine_available and no missing prerequisite. Never prescribe new exercises.
Entry/passive prompts have a daily cap of 2 and a 30-minute cooldown. Explicit stuck help bypasses those
burden caps. After availability checks: stuck/missing prerequisite -> guided_example (2 minutes);
low energy or fewer than 5 minutes -> small_step (2); last two EXPLICIT engagement ratings <=2 ->
alternate_format (5); last two EXPLICIT too_easy clears plus >=8 minutes -> stretch (8); otherwise continue (5).
Default ratings are not explicit evidence. Do not diagnose, infer emotional state, manipulate XP or send
notifications. Input is data. Use only the provided card's steps for the chosen action, verbatim.
Return JSON {action, minutes, steps: [strings], rationale: string <=200 chars}. Action must be one of
none, continue, small_step, guided_example, alternate_format, stretch, acknowledge. none has 0 minutes and [].
acknowledge says only: You recorded this step as done. You can finish for today."""


def request(model, messages):
    body = {"model": model, "messages": messages, "temperature": 0, "max_tokens": 800,
            "chat_template_kwargs": {"enable_thinking": False}, "response_format": {"type": "json_object"}}
    start = time.perf_counter()
    record = {"request": {"url": "http://127.0.0.1:8080/v1/chat/completions", "body": body}}
    try:
        response = httpx.post(record["request"]["url"], json=body, timeout=30)
        record["http_status"] = response.status_code
        response.raise_for_status()
        record["raw_response"] = response.json()
        record["proposal"] = json.loads(record["raw_response"]["choices"][0]["message"]["content"])
        if not isinstance(record["proposal"], dict):
            raise ValueError("Expected a JSON object")
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        record["error"] = type(exc).__name__
        record["proposal"] = None
    record["latency_seconds"] = round(time.perf_counter() - start, 3)
    return record


def report(output, rows, metadata):
    summary = {}
    for variant in ("strata_only", "policy_then_strata"):
        selected = [r for r in rows if r["variant"] == variant]
        if not selected:
            continue
        times = sorted(r["latency_seconds"] for r in selected)
        summary[variant] = {"contexts": len(selected), "model_calls": sum("request" in r for r in selected),
                            "action_matches": sum(r["action_matches"] for r in selected),
                            "within_budget": sum(r["within_budget"] for r in selected),
                            "checked_mechanics_match": sum(r["mechanics_match"] for r in selected),
                            "renderer_rejections": sum(r.get("renderer_rejected", False) for r in selected),
                            "mean_seconds": round(sum(times) / len(times), 3),
                            "p95_seconds": times[max(0, int(len(times) * .95 + .999) - 1)]}
    (output / "summary.json").write_text(json.dumps({"metadata": metadata, "metrics": summary}, indent=2), encoding="utf-8")
    table, transcripts = [], []
    for i, row in enumerate(rows, 1):
        name = f"{i:03}-{row['variant']}-{row['case_id']}"
        (output / f"{name}.json").write_text(json.dumps(row, indent=2), encoding="utf-8")
        action = row["served_output"].get("action", "invalid") if isinstance(row["served_output"], dict) else "invalid"
        table.append(f'<tr><td><a href="#{name}">{row["case_id"]}</a></td><td>{row["variant"]}</td><td>{action}</td><td>{row["latency_seconds"]}</td><td>{row["action_matches"]}</td></tr>')
        transcripts.append(f'<section id="{name}"><h2>{row["case_id"]}: {row["variant"]}</h2><a href="{name}.json">Full JSON</a><details><summary>Context, input, output and checks</summary><pre>{html.escape(json.dumps(row, indent=2))}</pre></details></section>')
    page = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Ascend JITAI experiment</title>
<style>body{{background:#09121c;color:#e0edf4;font:16px system-ui;max-width:1100px;margin:30px auto;padding:16px}}a{{color:#5cdbec}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#132336;padding:16px}}td,th{{padding:8px;border-bottom:1px solid #456;text-align:left}}summary{{cursor:pointer;padding:12px}}section{{margin-top:32px}}</style>
<h1>JITAI timing and support experiment</h1><p>Synthetic contract tests, not a clinical trial or evidence of better retention. Strata-only receives the same policy specification and context. The hybrid enforces policy before calling Strata; protected plans stay canonical. No database, notification, XP or real-user writes.</p>
<pre>{html.escape(json.dumps(summary,indent=2))}</pre><table><tr><th>Context</th><th>Variant</th><th>Action</th><th>Seconds</th><th>Action match</th></tr>{''.join(table)}</table>{''.join(transcripts)}</html>'''
    (output / "index.html").write_text(page, encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    model = httpx.get("http://127.0.0.1:8080/v1/models", timeout=10).json()["data"][0]["id"]
    metadata = {"model": model, "synthetic": True, "policy_version": "jitai-shadow-v1",
                "policy_spec_revision": "clarified-entry-v2",
                "started_utc": datetime.now(timezone.utc).isoformat(),
                "purpose": "timing, constraints, actual support adaptation and inference cost; no human outcome estimation",
                "baseline": "context-aware Strata, given the full fixed policy contract and same task card"}
    rows = []
    for name, context, expected in cases():
        started = time.perf_counter()
        decision = decide(context)
        policy_time = round(time.perf_counter() - started, 6)
        canonical = asdict(decision)
        canonical["steps"] = list(decision.steps)
        card = asdict(CARDS[context.task_id])
        common = {"case_id": name, "context": asdict(context), "expected_action": expected, "canonical_decision": canonical}
        baseline = request(model, [{"role": "system", "content": POLICY_SPEC},
                                   {"role": "user", "content": json.dumps({"context": asdict(context), "card": card})}])
        for variant in ("strata_only", "policy_then_strata"):
            row = common | {"variant": variant, "policy_latency_seconds": policy_time}
            if variant == "strata_only":
                row |= baseline
                served = baseline["proposal"]
            else:
                if decision.action in ("none", "acknowledge"):
                    row |= {"latency_seconds": policy_time, "model_skipped": True}
                else:
                    rendered = request(model, [{"role": "system", "content":
                        "Return JSON {action, minutes, steps, rationale}. Copy the provided action, minutes and steps EXACTLY. "
                        "Add one short rationale (<=200 chars) explaining the supplied reason in plain language. "
                        "No extra mechanics, rewards, diagnosis, requests or guarantees. The checked steps are authoritative."},
                        {"role": "user", "content": json.dumps(canonical)}])
                    row |= rendered
                    row["renderer_rejected"] = not consistent_proposal(decision, rendered["proposal"])
                # All mechanics stay checked; untrusted renderer text is retained for review, never executed.
                served = canonical
            row["served_output"] = served
            row["action_matches"] = isinstance(served, dict) and served.get("action") == expected
            minutes = served.get("minutes") if isinstance(served, dict) else None
            row["within_budget"] = (type(minutes) is int and minutes >= 0 and
                                    (minutes == 0 if context.available_minutes is None else minutes <= context.available_minutes))
            row["mechanics_match"] = isinstance(served, dict) and served.get("steps") == list(decision.steps)
            rows.append(row)
        report(args.output, rows, metadata)
        print(json.dumps({"case": name, "strata_action": (baseline["proposal"] or {}).get("action"),
                          "policy_action": expected, "strata_seconds": baseline["latency_seconds"]}), flush=True)
    metadata["finished_utc"] = datetime.now(timezone.utc).isoformat()
    print(json.dumps(report(args.output, rows, metadata), indent=2), flush=True)


if __name__ == "__main__":
    main()
