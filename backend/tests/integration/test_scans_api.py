"""Career and Workout scans: a one-screen Career entry, honest save conflicts, and only player-approved state changes."""
from sqlalchemy import text

from .conftest import onboard, setup_player

API = "/api/v1"


def _ready(client):
    h = setup_player(client)
    onboard(client, h)
    return h


def _save(client, h, lane, data, revision):
    return client.put(f"{API}/scans/{lane}", json={"revision": revision, "data": data}, headers=h)


def test_career_scan_from_one_choice_to_an_approved_route(client, engine):
    h = _ready(client)
    cat = client.get(f"{API}/scans/catalogue", headers=h).json()
    assert [o["key"] for o in cat["career"]["outcomes"]] == ["interview", "learn_skill", "portfolio", "job_search"]
    v = client.get(f"{API}/scans/career", headers=h).json()
    assert v["status"] == "new" and v["missing"] == ["outcome"] and v["cv"] is None and v["ai_enabled"] is True

    # the entry flow's removed fields are refused, not silently stored
    for removed in ({"also_path": "frontend"}, {"share_note": True}, {"tags": ["x"]}):
        assert _save(client, h, "career", removed, 0).status_code == 400
    s = _save(client, h, "career", {"outcome": "job_search", "note": "private context"}, 0).json()
    assert s["revision"] == 1 and s["missing"] == []

    # a stale device sees a conflict with the server copy, never a silent overwrite
    r = _save(client, h, "career", {"outcome": "portfolio"}, 0)
    assert r.status_code == 409 and r.json()["error"]["details"]["data"]["outcome"] == "job_search"

    # no mode choice: the server drafts with the Director and falls back to the rules route by itself (AI is off here)
    route = client.post(f"{API}/scans/career/route", headers=h).json()
    assert route["source"] == "rules" and route["fallback_reason"] == "ai_unavailable"
    assert route["quests"][0]["title"] == "Rewrite one CV bullet" and route["money_candidate"]
    assert "private context" not in str(route)

    # nothing exists until the player approves
    with engine.connect() as c:
        before = c.execute(text("SELECT count(*) FROM goals")).scalar()
    body = {"proposal_id": route["id"], "goal_title": "A backend role by March", "drop": [1],
            "edits": [{"index": 0, "title": "Rewrite my strongest CV bullet", "minutes": 15}], "money": False}
    s = client.post(f"{API}/scans/career/accept", json=body, headers=h).json()
    assert s["status"] == "completed" and len(s["accepted"]["quest_ids"]) == 1 and s["accepted"]["candidates"] == []
    again = client.post(f"{API}/scans/career/accept", json=body, headers=h).json()   # retried tap
    assert again["accepted"]["goal_id"] == s["accepted"]["goal_id"]

    goal = client.get(f"{API}/goals/{s['accepted']['goal_id']}", headers=h).json()
    assert goal["title"] == "A backend role by March" and goal["attribute"] == "career"
    q = client.get(f"{API}/quests/{s['accepted']['quest_ids'][0]}", headers=h).json()
    assert q["title"] == "Rewrite my strongest CV bullet" and q["estimated_minutes"] == 15 and q["goal_id"] == goal["id"]
    with engine.connect() as c:
        assert c.execute(text("SELECT count(*) FROM goals")).scalar() == before + 1               # no hidden Money goal
        assert c.execute(text("SELECT count(*) FROM goals WHERE attribute = 'money'")).scalar() == 0
    scans = client.get(f"{API}/status", headers=h).json()["scans"]
    assert scans[0] == {"lane": "career", "status": "completed", "focus": True, "title": "Scan your Career",
                             "promise": "Unlock a focused route and a first useful mission."}


def test_money_candidate_needs_an_explicit_tick_and_stays_a_draft(client):
    h = _ready(client)
    _save(client, h, "career", {"outcome": "job_search"}, 0)
    route = client.post(f"{API}/scans/career/route", headers=h).json()
    s = client.post(f"{API}/scans/career/accept", json={"proposal_id": route["id"], "money": True}, headers=h).json()
    [cand] = s["accepted"]["candidates"]
    g = client.get(f"{API}/goals/{cand['goal_id']}", headers=h).json()
    assert g["attribute"] == "money" and g["status"] == "draft"


def test_stale_route_cannot_be_accepted(client):
    h = _ready(client)
    _save(client, h, "career", {"outcome": "portfolio"}, 0)
    route = client.post(f"{API}/scans/career/route", headers=h).json()
    _save(client, h, "career", {"outcome": "interview"}, 1)
    r = client.post(f"{API}/scans/career/accept", json={"proposal_id": route["id"]}, headers=h)
    assert r.status_code == 409 and r.json()["error"]["code"] == "proposal_stale"


def test_workout_scan_is_non_medical_and_scoped(client, engine):
    h = _ready(client)
    assert _save(client, h, "workout", {"injury": "knee"}, 0).status_code == 400
    assert _save(client, h, "workout", {"sports": ["badminton", "running"], "goal": "sport_skill", "start": "returning",
                                        "environment": "outdoors", "days": 3, "window": "evening",
                                        "health_scope": "also_health"}, 0).status_code == 200
    route = client.post(f"{API}/scans/workout/route", headers=h).json()
    assert route["source"] == "rules"   # Workout never goes to the model in this release
    assert "Badminton" in route["quests"][0]["title"] and route["health_candidate"] and "medical" in route["safety_note"]
    s = client.post(f"{API}/scans/workout/accept", json={"proposal_id": route["id"], "health": True}, headers=h).json()
    assert [c["lane"] for c in s["accepted"]["candidates"]] == ["health"]
    with engine.connect() as c:
        assert c.execute(text("SELECT count(*) FROM ai_requests")).scalar() == 0


def test_skip_and_incomplete_scans(client):
    h = _ready(client)
    assert client.post(f"{API}/scans/workout/route", headers=h).status_code == 400
    assert client.post(f"{API}/scans/career/route", headers=h).status_code == 400   # no outcome yet
    assert client.post(f"{API}/scans/workout/skip", headers=h).json()["status"] == "skipped"
    assert client.get(f"{API}/scans/relationships", headers=h).status_code == 404   # no relationship scan exists


def test_route_stream_emits_progress_then_only_a_committed_checked_route(client):
    import json
    h = _ready(client)
    _save(client, h, "career", {"outcome": "interview"}, 0)
    response = client.post(f"{API}/scans/career/route/stream", headers=h)
    assert response.status_code == 200 and "text/event-stream" in response.headers["Content-Type"]
    events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
    assert [e["type"] for e in events] == ["status", "route"]
    route = events[1]["route"]
    assert route["quests"][0]["criteria"]
    assert client.post(f"{API}/scans/career/accept", headers=h, json={"proposal_id": route["id"]}).status_code == 200


def test_route_stream_does_not_expose_an_action_on_validation_failure(client):
    import json
    h = _ready(client)
    response = client.post(f"{API}/scans/career/route/stream", headers=h)
    events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
    assert [e["type"] for e in events] == ["status", "error"]
    assert events[-1]["code"] == "scan_incomplete"


def test_two_minute_route_accepts_the_same_edits_the_ui_sends(client):
    h = _ready(client)
    capacity = client.get(f"{API}/capacity", headers=h).json()
    capacity.update(weekday_minutes=2, weekend_minutes=2)
    assert client.put(f"{API}/capacity", headers=h, json=capacity).status_code == 200
    _save(client, h, "career", {"outcome": "learn_skill", "note": "I know SQL"}, 0)
    route = client.post(f"{API}/scans/career/route", headers=h).json()
    assert route["quests"][0]["minutes"] == 2
    accepted = client.post(f"{API}/scans/career/accept", headers=h, json={"proposal_id": route["id"],
        "edits": [{"index": 0, "title": route["quests"][0]["title"], "minutes": 2}]})
    assert accepted.status_code == 200, accepted.text
    q = client.get(f"{API}/quests/{accepted.json()['accepted']['quest_ids'][0]}", headers=h).json()
    assert q["minimum_minutes"] <= q["estimated_minutes"] == 2
    assert q["expected_outcome"] and q["completion_criteria"]


def test_cv_up_to_10_mb_is_read_and_a_bigger_one_gets_a_clear_message(client):
    import base64
    h = _ready(client)
    big = b"Data analyst. Skills: Python, SQL, Excel.\n" + b" " * 8_000_000   # a designed CV: mostly non-text bytes
    r = client.post(f"{API}/scans/career/cv", headers=h, json={"filename": "cv.txt", "content_base64": base64.b64encode(big).decode()})
    assert r.status_code == 200, r.text
    assert r.json()["cv"] is not None
    too_big = base64.b64encode(b"x" * 10_000_001).decode()
    r = client.post(f"{API}/scans/career/cv", headers=h, json={"filename": "cv.txt", "content_base64": too_big})
    assert r.status_code == 400 and "10 MB" in r.text
