from tools.evaluate_strata import cases, quality_flags, summary


def test_evaluation_keeps_constraint_failures_separate_from_latency():
    case = next(c for c in cases() if c["id"] == "learn_skill-python_beginner")
    flags = quality_flags(case, {"quests": [{"title": "Choose a project", "description": "Think about it", "minutes": 20, "criteria": []}]})
    assert {"setup_first_action", "over_available_minutes", "missing_completion_criteria", "named_skill_not_used"} <= set(flags)
    rows = [{"variant": "baseline", "gateway_status": "timeout", "served_source": "rules", "flags": flags,
             "elapsed_seconds": 30, "case": case}]
    result = summary(rows)["baseline"]
    assert result["n"] == 1 and result["fallback"] == 1 and result["ai_accepted"] == 0
    assert result["median_seconds"] == 30 and result["gateway_statuses"] == {"timeout": 1}


def test_synthetic_career_matrix_covers_every_outcome_and_profile():
    matrix = cases()
    assert len(matrix) == 32 and len({c["id"] for c in matrix}) == 32
    assert {c["snapshot"]["outcome"] for c in matrix} == {"interview", "learn_skill", "portfolio", "job_search"}


def test_fast_treatment_explicitly_disables_thinking_in_the_recorded_request(monkeypatch):
    import httpx
    from app.core.config import Settings
    from tools.evaluate_strata import run_gateway

    monkeypatch.setattr(httpx, "post", lambda url, **kw: httpx.Response(200, json={
        "choices": [{"message": {"content": '{"summary":"Practise one answer.","milestones":["One answer saved"],"quests":[{"title":"Give one answer","minutes":5,"description":"Say the answer aloud and save one improvement.","criteria":["Answer given"]}]}'}, "finish_reason": "stop"}],
    }, request=httpx.Request("POST", url)))
    settings = Settings(ai_enabled=True, ai_base_url="http://local.test/v1", ai_model="test", ai_reasoning_budget_tokens=0)
    row = run_gateway(cases()[0], settings, "director_v3", no_thinking=True)
    assert row["gateway_status"] == "ok"
    request = row["request"]["body"]
    assert request["chat_template_kwargs"] == {"enable_thinking": False}
    assert "reasoning_budget_tokens" not in request and request["max_tokens"] == 1500
