import json
from uuid import UUID
import httpx
import pytest
from sqlalchemy import select
from app.core.config import get_settings
from app.core.timeutil import local_date, utcnow
from app.db import models as m
from app.services import practice
from .conftest import setup_player, onboard

API = "/api/v1/practice"


def ready(client):
    h = setup_player(client); onboard(client, h)
    return h


def start(client, h, **kw):
    return client.post(API + "/sessions", headers=h, json={"topic_key": "python", **kw})


def answer(client, h, sid, index, selected):
    return client.post(f"{API}/sessions/{sid}/answers", headers=h, json={"question_index": index, "selected_index": selected})


def test_daily_session_resumes_without_answer_keys_or_rerolls(client, db_factory, monkeypatch):
    h = ready(client)
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: pytest.fail("Bank must not call AI"))
    assert client.get(API, headers=h).json()["session"] is None
    r = start(client, h)
    assert r.status_code == 200, r.text
    row = r.json()
    assert len(row["questions"]) == 5 and not row["answers"] and row["xp_awarded"] == 0
    assert "correct_index" not in r.text and "explanation" not in r.text
    export = client.get("/api/v1/me/export", headers=h)
    assert export.status_code == 200
    assert "correct_index" not in json.dumps(export.json()["practice_sessions"][0]["questions"])
    assert start(client, h, topic_key="money").json()["id"] == row["id"]
    assert client.get(API, headers=h).json()["session"]["id"] == row["id"]
    with db_factory() as db:
        assert db.query(m.PracticeSession).count() == 1
        assert db.query(m.XpLedger).count() == db.query(m.Evidence).count() == db.query(m.AiRequest).count() == 0


def test_server_grades_once_locks_answers_and_caps_xp_without_clearing_quest(client, db_factory):
    h = ready(client); row = start(client, h).json(); sid = row["id"]
    with db_factory() as db:
        keys = db.get(m.PracticeSession, UUID(sid)).questions
        quest_states = [(str(q.id), q.status) for q in db.scalars(select(m.Quest))]
    assert answer(client, h, sid, 1, 0).status_code == 409
    for i, q in enumerate(keys):
        selected = (q["correct_index"] + 1) % len(q["options"]) if i == 0 else q["correct_index"]
        result = answer(client, h, sid, i, selected)
        assert result.status_code == 200, result.text
        assert result.json()["answers"][i]["correct"] == (i != 0)
        if i < 4: assert result.json()["xp_awarded"] == 0
    done = result.json()
    assert done["completed"] and done["correct"] == 4 and done["xp_awarded"] == 8
    assert not done["quest_cleared"] and not done["skill_evidence_awarded"]
    assert answer(client, h, sid, 4, keys[4]["correct_index"]).json()["xp_awarded"] == 8
    assert answer(client, h, sid, 4, (keys[4]["correct_index"]+1) % len(keys[4]["options"])).status_code == 409
    with db_factory() as db:
        assert db.query(m.XpLedger).count() == 1 and db.query(m.Evidence).count() == 0
        assert [(str(q.id), q.status) for q in db.scalars(select(m.Quest))] == quest_states


def test_daily_five_after_a_battle_only_pays_what_is_left_of_the_cap(client, db_factory):
    h = ready(client); sid = start(client, h).json()["id"]
    with db_factory() as db:
        keys, p = db.get(m.PracticeSession, UUID(sid)).questions, db.scalar(select(m.Player))
        db.add(m.XpLedger(player_id=p.id, idempotency_key="battle:x", amount=8, attribute="career", reason="Boss battle", breakdown=[],
                          occurred_at=utcnow(), local_date=local_date(p.timezone)))
        db.commit()
    for i, q in enumerate(keys):
        done = answer(client, h, sid, i, q["correct_index"]).json()
    assert done["correct"] == 5 and done["xp_awarded"] == 2


def test_all_wrong_has_no_xp_and_client_cannot_supply_grade(client, db_factory):
    h = ready(client); row = start(client, h).json(); sid = row["id"]
    assert client.post(f"{API}/sessions/{sid}/answers", headers=h, json={"question_index": 0, "selected_index": 0, "correct": True, "xp": 500}).status_code == 422
    assert answer(client, h, sid, -1, 0).status_code == 422
    assert answer(client, h, sid, 0, True).status_code == 422
    with db_factory() as db: keys = db.get(m.PracticeSession, UUID(sid)).questions
    for i, q in enumerate(keys): result = answer(client, h, sid, i, (q["correct_index"]+1) % len(q["options"]))
    assert result.json()["xp_awarded"] == 0
    with db_factory() as db: assert db.query(m.XpLedger).count() == 0


def test_foreign_sessions_goals_and_quests_cannot_be_read_or_used(client, monkeypatch):
    h = ready(client); row = start(client, h).json()
    goals = client.get("/api/v1/goals", headers=h).json()
    monkeypatch.setattr(get_settings(), "allow_registration", True)
    other = setup_player(client, email="practice-other@example.com"); onboard(client, other)
    assert client.get(f"{API}/sessions/{row['id']}", headers=other).status_code == 404
    assert answer(client, other, row["id"], 0, 0).status_code == 404
    assert start(client, other, goal_id=goals[0]["id"]).status_code == 404


@pytest.mark.parametrize("payload,expected", [
    ({"question_ids": [f"python:{i}" for i in range(5)]}, "strata_selected"),
    ({"question_ids": ["python:0"]*5}, "bank_ai_unavailable"),
    ({"question_ids": [f"web:{i}" for i in range(5)]}, "bank_ai_unavailable"),
])
def test_ai_selection_is_allowlisted_with_fallback_and_no_rewards(client, db_factory, monkeypatch, payload, expected):
    h = ready(client)
    s = get_settings()
    monkeypatch.setattr(s, "ai_enabled", True); monkeypatch.setattr(s, "ai_base_url", "http://strata.test/v1"); monkeypatch.setattr(s, "ai_model", "synthetic")
    sent = []
    def model(url, **kw):
        sent.append(kw["json"])
        return httpx.Response(200, request=httpx.Request("POST", url), json={"choices": [{"message": {"content": json.dumps(payload)}}]})
    monkeypatch.setattr(httpx, "post", model)
    row = start(client, h, mode="ai").json()
    assert row["source"] == expected and len(row["questions"]) == 5 and row["xp_awarded"] == 0
    assert set(json.loads(sent[0]["messages"][1]["content"])) == {"topic", "candidates"}
    with db_factory() as db: assert db.query(m.XpLedger).count() == 0
