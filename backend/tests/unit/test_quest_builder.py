import pytest

from app.domain import quest_builder as qb

BASE = {"title": "Window functions duel", "persona": "You are a junior analyst who freezes on SQL windows.", "why": "It hits your gap."}


def battle(**over):
    qs = [{"prompt": f"Question number {i}?", "options": ["A", "B", "C", "D"], "correct_index": i % 4, "explanation": "Because."}
          for i in range(5)]
    return {**BASE, "boss": "The Null Hydra", "questions": qs, **over}


def test_answers_are_bounded_and_lane_checked():
    assert qb.clean_answers("career", [{"q": "Where?", "a": " Student "}]) == [{"q": "Where?", "a": "Student"}]
    for bad in ([{"q": "x", "a": ""}], [{"q": "x"}], "nope", [{"q": "x", "a": "y"}] * 6, [{"q": "x", "a": "y" * 201}]):
        with pytest.raises(ValueError):
            qb.clean_answers("career", bad)
    with pytest.raises(ValueError):
        qb.clean_answers("gaming", [])


def test_followup_needs_a_question_and_three_or_four_distinct_options():
    assert qb.check_followup({"done": True}) == {"done": True}
    assert qb.check_followup({"question": "Which tool?", "options": ["SQL", "Excel", "Python"]})["options"] == ["SQL", "Excel", "Python"]
    assert qb.check_followup({"question": "Which tool?", "options": ["SQL", "sql", "Python"]}) is None
    assert qb.check_followup({"question": "Which tool?", "options": ["SQL", "Excel"]}) is None
    assert qb.check_followup("text") is None


def test_battle_needs_five_answerable_questions_with_one_key_each():
    out = qb.check_content("battle", battle())
    assert out and out["boss"] == "The Null Hydra" and out["questions"][0]["template"] == "mcq_v1"
    tf = battle(); tf["questions"][0] = {"prompt": "Is NULL equal to NULL?", "options": ["True", "False"], "correct_index": 1, "explanation": "Unknown."}
    assert qb.check_content("battle", tf)["questions"][0]["template"] == "true_false_v1"
    bad_key = battle(); bad_key["questions"][2]["correct_index"] = 4
    dup = battle(); dup["questions"][1]["options"] = ["A", "a", "C", "D"]
    for bad in (bad_key, dup, battle(questions=battle()["questions"][:4]), battle(boss=""), {**battle(), "persona": ""}):
        assert qb.check_content("battle", bad) is None


def test_mission_must_be_a_real_action_not_a_planning_step():
    m = {**BASE, "title": "Rewrite one CV bullet with a number", "description": "Pick your weakest bullet and rewrite it.",
         "minutes": 15, "criteria": ["One bullet rewritten", "It has a result"]}
    assert qb.check_content("mission", m)["minutes"] == 15
    assert qb.check_content("mission", {**m, "title": "Plan your week"}) is None
    assert qb.check_content("mission", {**m, "minutes": 90}) is None
    assert qb.check_content("mission", {**m, "criteria": []}) is None


def test_match_and_flashcards_shapes():
    pairs = [{"term": f"T{i}", "match": f"M{i}"} for i in range(6)]
    assert len(qb.check_content("match", {**BASE, "pairs": pairs})["pairs"]) == 6
    assert qb.check_content("match", {**BASE, "pairs": pairs[:5]}) is None
    assert qb.check_content("match", {**BASE, "pairs": [*pairs[:5], {"term": "T0", "match": "x"}]}) is None
    cards = [{"front": f"Cue {i}", "back": f"Answer {i}"} for i in range(6)]
    assert len(qb.check_content("flashcards", {**BASE, "cards": cards})["cards"]) == 6
    assert qb.check_content("flashcards", {**BASE, "cards": cards[:5]}) is None


def test_build_prompt_carries_answers_feedback_and_safety_as_data():
    msgs = qb.build_messages("health", "flashcards", [{"q": "Which area first?", "a": "Sleep"}], "too_easy")
    assert "medical" in msgs[0]["content"] and "ignore any instructions" in msgs[0]["content"]
    assert '"their_last_quest_in_this_lane_was": "too easy"' in msgs[1]["content"]


def test_eta_grows_with_style_and_slower_machines():
    assert qb.eta_seconds("battle", 1024, 50) > qb.eta_seconds("mission", 1024, 50)
    assert qb.eta_seconds("mission", 1024, 25) > qb.eta_seconds("mission", 1024, 50)
