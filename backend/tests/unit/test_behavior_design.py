from types import SimpleNamespace

from app.domain.behavior_design import first_step, quest_hash, support_trace


def test_content_identity_survives_timer_changes_but_not_instruction_edits():
    q = SimpleNamespace(title="Rewrite one CV bullet", description="Open your own CV.\nRewrite one bullet.",
                        expected_outcome=None, completion_criteria=["Bullet saved"], status="planned")
    identity = quest_hash(q)
    q.status = "in_progress"
    assert quest_hash(q) == identity and first_step(q) == "Open your own CV."
    q.description = "Use only a toy CV example."
    assert quest_hash(q) != identity
    q.description = "x" * 501
    assert first_step(q) == q.title  # No chopped qualification/instruction.


def test_support_codes_do_not_invent_progression_substitution_or_demonstration():
    for action in ("none", "acknowledge"):
        assert support_trace(action, ("Acknowledge",))["bct_codes"] == []
    for action in ("small_step", "alternate_format", "guided_example", "stretch", "continue"):
        trace = support_trace(action, ("Use the actual task instructions",))
        assert trace["bct_codes"] == ["4.1"]
        assert trace["efficacy"] == "not_established"
    assert support_trace("continue", ())["bct_codes"] == []
