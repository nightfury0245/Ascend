import pytest
from app.domain import practice as p


@pytest.mark.parametrize("topic", list(p.TOPICS))
def test_bank_variants_are_five_distinct_plain_text_questions_with_valid_keys(topic):
    for seed in range(30):
        questions = p.build(topic, seed)
        assert len(questions) == len({q["id"] for q in questions}) == 5
        for q in questions:
            assert q["template"] in ("mcq_v1", "true_false_v1")
            assert len(q["options"]) in (2, 4) and len(set(q["options"])) == len(q["options"])
            assert 0 <= q["correct_index"] < len(q["options"]) and q["explanation"]
    assert p.build(topic, 5) == p.build(topic, 5)


def test_ai_cannot_inject_questions_other_topics_or_duplicate_ids():
    for ids in ([], ["python:0"] * 5, p.candidates("web")[:5], ["python:99"] * 5, p.candidates("python")):
        with pytest.raises(ValueError): p.build("python", 0, ids)
    assert p.topic_for("AI / ML foundations") == "ai"
    assert p.topic_for("Python backend interview") == "python"
    assert p.topic_for("Track spending", "money") == "money"
