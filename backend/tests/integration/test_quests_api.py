import threading
from datetime import date, timedelta

from fastapi.testclient import TestClient

from .conftest import finish, make_quest, onboard, setup_player, skill_id

API = "/api/v1"


def _ready(client):
    h = setup_player(client)
    onboard(client, h)
    return h


def test_create_quest_with_all_fields(client):
    h = _ready(client)
    goal = client.get(f"{API}/goals", headers=h).json()[0]
    sid = skill_id(client, h, "wealth", "Graphs")
    q = make_quest(client, h, skill_id=sid, goal_id=goal["id"], milestone_id=goal["milestones"][0]["id"], priority="high",
                   description="Two unseen mediums", expected_outcome="Two independent solves",
                   completion_criteria=["No hints", "Approach in 2 lines"], deadline=(date.today() + timedelta(days=5)).isoformat())
    assert q["skill_name"] == "Graphs" and q["goal_title"] == goal["title"] and q["status"] == "planned"
    assert q["completion_criteria"] == ["No hints", "Approach in 2 lines"] and q["created_at"]
    assert client.post(f"{API}/quests", json={"title": "x", "attribute": "wealth", "estimated_minutes": 10,
                                              "minimum_minutes": 20}, headers=h).status_code == 400
    assert client.post(f"{API}/quests", json={"title": "x", "attribute": "wealth", "estimated_minutes": 10,
                                              "scheduled_date": "2020-01-01"}, headers=h).status_code == 400
    assert client.post(f"{API}/quests", json={"title": "x", "attribute": "wealth", "estimated_minutes": 10,
                                              "host_category": "exercise"}, headers=h).status_code == 400
    assert client.post(f"{API}/quests", json={"title": "x", "attribute": "wealth"}, headers=h).status_code == 422


def test_lifecycle_and_invalid_transitions(client):
    h = _ready(client)
    q = make_quest(client, h)
    r = client.post(f"{API}/quests/{q['id']}/pause", headers=h)
    assert r.status_code == 409 and r.json()["error"]["code"] == "invalid_transition"
    assert client.post(f"{API}/quests/{q['id']}/start", headers=h).json()["status"] == "in_progress"
    assert client.post(f"{API}/quests/{q['id']}/pause", headers=h).json()["status"] == "paused"
    assert client.post(f"{API}/quests/{q['id']}/start", headers=h).json()["status"] == "in_progress"
    res = finish(client, h, q["id"])
    assert res["quest"]["status"] == "done" and res["xp"]["amount"] > 0
    again = client.post(f"{API}/quests/{q['id']}/complete", json={"outcome": "cleared", "actual_minutes": 5, "feel": "right",
                                                                  "engagement": 3}, headers=h)
    assert again.status_code == 409
    assert client.patch(f"{API}/quests/{q['id']}", json={"title": "new"}, headers=h).status_code == 409
    keys = [e["key"] for e in client.get(f"{API}/xp-ledger", headers=h).json()["items"]]
    assert keys.count(f"quest:{q['id']}:completion") == 1


def test_skip_reschedule_cancel(client):
    h = _ready(client)
    q = make_quest(client, h)
    assert client.post(f"{API}/quests/{q['id']}/skip", json={"reason": ""}, headers=h).status_code == 422
    assert client.post(f"{API}/quests/{q['id']}/skip", json={"reason": "No time"}, headers=h).json()["status"] == "skipped"
    tomorrow = (date.today() + timedelta(days=2)).isoformat()
    r = client.post(f"{API}/quests/{q['id']}/reschedule", json={"date": tomorrow}, headers=h).json()
    assert r["status"] == "planned" and r["reschedule_count"] == 1
    assert client.post(f"{API}/quests/{q['id']}/reschedule", json={"date": "2020-01-01"}, headers=h).status_code == 400
    client.post(f"{API}/quests/{q['id']}/reschedule", json={"date": tomorrow}, headers=h)
    limit = client.post(f"{API}/quests/{q['id']}/reschedule", json={"date": tomorrow}, headers=h)
    assert limit.status_code == 409
    assert client.post(f"{API}/quests/{q['id']}/reschedule", json={"date": tomorrow, "confirm": True}, headers=h).status_code == 200
    assert client.post(f"{API}/quests/{q['id']}/cancel", json={"reason": "Not relevant"}, headers=h).json()["status"] == "cancelled"
    log = client.get(f"{API}/system-log", headers=h).json()
    assert any(e["code"] == "quest_skipped" and "No time" in e["change"] for e in log)


def test_feedback_validation(client):
    h = _ready(client)
    q = make_quest(client, h)
    r = client.post(f"{API}/quests/{q['id']}/complete", json={"outcome": "not_cleared", "actual_minutes": 10,
                                                              "feel": "too_hard", "engagement": 2}, headers=h)
    assert r.status_code == 400
    assert client.get(f"{API}/quests/{q['id']}", headers=h).json()["status"] == "planned"   # nothing changed
    r = client.post(f"{API}/quests/{q['id']}/complete", json={"outcome": "cleared", "actual_minutes": 10, "feel": "meh",
                                                              "engagement": 2}, headers=h)
    assert r.status_code == 422


def test_if_match_conflict(client):
    h = _ready(client)
    q = make_quest(client, h)
    r = client.post(f"{API}/quests/{q['id']}/start", headers={**h, "If-Match": "7"})
    assert r.status_code == 409 and r.json()["error"]["details"]["current_version"] == 0
    assert client.post(f"{API}/quests/{q['id']}/start", headers={**h, "If-Match": "0"}).status_code == 200


def test_idempotency_key_replays_the_first_response(client):
    h = _ready(client)
    q = make_quest(client, h)
    body = {"outcome": "cleared", "actual_minutes": 45, "feel": "right", "engagement": 4}
    first = client.post(f"{API}/quests/{q['id']}/complete", json=body, headers={**h, "Idempotency-Key": "abc-1"})
    second = client.post(f"{API}/quests/{q['id']}/complete", json=body, headers={**h, "Idempotency-Key": "abc-1"})
    assert first.status_code == second.status_code == 200 and first.json() == second.json()
    other = client.post(f"{API}/quests/{q['id']}/complete", json={**body, "actual_minutes": 5}, headers={**h, "Idempotency-Key": "abc-1"})
    assert other.status_code == 409 and other.json()["error"]["code"] == "idempotency_mismatch"
    keys = [e["key"] for e in client.get(f"{API}/xp-ledger", headers=h).json()["items"]]
    assert keys.count(f"quest:{q['id']}:completion") == 1


def test_concurrent_completion_awards_xp_once(client):
    h = _ready(client)
    q = make_quest(client, h)
    from app.main import app
    results = []

    def go():
        with TestClient(app) as c:
            results.append(c.post(f"{API}/quests/{q['id']}/complete", json={"outcome": "cleared", "actual_minutes": 40,
                                                                             "feel": "right", "engagement": 4}, headers=h).status_code)
    threads = [threading.Thread(target=go) for _ in range(4)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(results) == [200, 409, 409, 409]
    keys = [e["key"] for e in client.get(f"{API}/xp-ledger", headers=h).json()["items"]]
    assert keys.count(f"quest:{q['id']}:completion") == 1


def test_list_filters(client):
    h = _ready(client)
    make_quest(client, h, attribute="health", title="Run", kind="side")
    make_quest(client, h)
    assert {q["title"] for q in client.get(f"{API}/quests?attribute=health", headers=h).json()} == {"Run"}
    assert all(q["kind"] == "side" for q in client.get(f"{API}/quests?kind=side", headers=h).json())
