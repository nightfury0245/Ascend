"""Rebuild the readable transcript report and add inspectable validator diagnostics."""
import argparse
import hashlib
import json
from pathlib import Path

from evaluate_strata import quality_flags, save_report


def rejection_reasons(out: object) -> list[str]:
    if not isinstance(out, dict):
        return ["response is not a JSON object"]
    reasons = []
    quests = out.get("quests")
    if not isinstance(quests, list) or not quests:
        return ["no quest array"]
    for index, quest in enumerate(quests[:2], 1):
        if not isinstance(quest, dict):
            reasons.append(f"quest {index} is not an object")
            continue
        if not isinstance(quest.get("minutes"), int) or not 5 <= quest["minutes"] <= 30:
            reasons.append(f"quest {index} minutes outside 5-30: {quest.get('minutes')}")
        title = quest.get("title")
        if not isinstance(title, str) or not 3 <= len(title) <= 160:
            reasons.append(f"quest {index} title has invalid length/type")
        criteria = quest.get("criteria")
        if not isinstance(criteria, list) or not all(isinstance(c, str) and len(c) <= 200 for c in criteria[:3]):
            reasons.append(f"quest {index} criteria has invalid type/length")
    from app.domain.scans import SETUP_ACTION
    first_title = quests[0].get("title", "") if isinstance(quests[0], dict) else ""
    if isinstance(first_title, str) and SETUP_ACTION.match(first_title):
        reasons.append("first title starts with a setup action")
    if not isinstance(out.get("summary"), str) or len(out["summary"]) > 300:
        reasons.append("summary missing or longer than 300 characters")
    milestones = out.get("milestones")
    if not isinstance(milestones, list) or not all(isinstance(m, str) and 3 <= len(m) <= 160 for m in milestones[:3]):
        reasons.append("milestones have invalid type/length")
    return reasons


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    meta = json.loads((args.directory / "summary.json").read_text(encoding="utf-8"))["metadata"]
    records = []
    for path in sorted(args.directory.glob("[0-9][0-9][0-9]-*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("case", {}).get("feature") == "career":
            record["flags"] = quality_flags(record["case"], record["served_output"])
            try:
                out = json.loads(record["raw_response"]["choices"][0]["message"]["content"])
                record["proposed_output"] = out
                record["rejection_reasons"] = rejection_reasons(out)
                record["proposed_flags"] = quality_flags(record["case"], out) if isinstance(out, dict) else ["not_object"]
                if isinstance(out, dict) and any(len(q.get("description", "")) > 300 for q in out.get("quests", [])[:2]
                                                if isinstance(q, dict) and isinstance(q.get("description", ""), str)):
                    record["proposed_flags"].append("description_truncated_by_gateway")
            except (ValueError, KeyError, IndexError, TypeError):
                record["rejection_reasons"] = [record.get("transport_error", "no parseable JSON response")]
        elif record.get("case", {}).get("feature") == "goal":
            from app.ai.gateway import GoalProposal, _valid
            try:
                proposal = GoalProposal.model_validate_json(record["raw_response"]["choices"][0]["message"]["content"])
                record["rejection_reasons"] = [] if _valid(proposal) else [
                    f"attribute/skill pair not in usable catalogue: {proposal.attribute}/{proposal.skill_key}"]
            except (ValueError, KeyError, IndexError, TypeError):
                record["rejection_reasons"] = [record.get("transport_error", "invalid goal JSON/schema")]
        records.append(record)
    root = Path(__file__).resolve().parents[1]
    meta["source_sha256"] = {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                             for name in ("app/ai/gateway.py", "app/domain/scans.py", "app/services/quests.py")}
    meta["source_fingerprint_phase"] = "at report review; exact request bodies are retained for every model call"
    meta["hardware"] = "RTX 3060 12 GiB; desktop RAM approximately 64 GiB; Strata IQ3_S preset; sequential calls"
    meta["cache_note"] = "Alternating system prompts changes prefix-cache behaviour; compare warm repeats separately. No multi-user load test."
    meta["diagnostic_note"] = "Quality flags are deterministic review signals. They do not measure dopamine or retention."
    save_report(args.directory, records, meta)
    diagnostics = [{"case": r["case"]["id"], "variant": r["variant"], "status": r["gateway_status"],
                    "reasons": r.get("rejection_reasons", []), "proposed_flags": r.get("proposed_flags", [])}
                   for r in records if r.get("gateway_status") in ("invalid", "timeout", "error")]
    (args.directory / "review-diagnostics.json").write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")
    print(json.dumps({"records": len(records), "failures": diagnostics}, indent=2))


if __name__ == "__main__":
    main()
