from .conftest import ONBOARDING, make_quest, onboard, setup_player, skill_id

API = "/api/v1"


def test_onboarding_validation(client):
    h = setup_player(client)
    three_focus = dict(ONBOARDING, priorities={**ONBOARDING["priorities"], "health": "focus", "wisdom": "focus"})
    r = client.post(f"{API}/onboarding/complete", json=three_focus, headers=h)
    assert r.status_code == 409 and r.json()["error"]["code"] == "priority_limit"
    four_values = dict(ONBOARDING, north_star={**ONBOARDING["north_star"], "values": ["a", "b", "c", "d"]})
    assert client.post(f"{API}/onboarding/complete", json=four_values, headers=h).status_code == 422
    missing = dict(ONBOARDING, priorities={"health": "grow"})
    assert client.post(f"{API}/onboarding/complete", json=missing, headers=h).status_code == 400
    bad_skill = dict(ONBOARDING, development_areas=[{"attribute": "wealth", "skill_key": "juggling"}])
    assert client.post(f"{API}/onboarding/complete", json=bad_skill, headers=h).status_code == 400
    onboard(client, h)
    assert client.post(f"{API}/onboarding/complete", json=ONBOARDING, headers=h).status_code == 409


def test_status_radar_is_persisted_data_in_clockwise_order(client):
    h = setup_player(client)
    onboard(client, h)
    s = client.get(f"{API}/status", headers=h).json()
    assert [r["attribute"] for r in s["radar"]] == ["health", "wealth", "wisdom", "connection", "character", "contribution"]
    assert all(r["development"] == 0 for r in s["radar"])
    assert s["north_star"]["values"] == ["Craft", "Freedom", "Family"]
    assert s["player"]["level"] == 1 and s["player"]["rank"] == "E"
    assert s["today"]["items"], "a first plan is generated"
    attrs = client.get(f"{API}/attributes", headers=h).json()
    assert {a["key"]: a["priority"] for a in attrs}["contribution"] == "dormant"


def test_attribute_detail_skill_tree_and_customisation(client):
    h = setup_player(client)
    onboard(client, h)
    detail = client.get(f"{API}/attributes/connection", headers=h).json()
    names = {s["name"]: s for s in detail["skills"]}
    assert len(names) == 6 and names["Intimacy"]["private"] and names["Community"]["undiscovered"]
    assert not names["Family"]["undiscovered"]
    wealth = client.get(f"{API}/attributes/wealth", headers=h).json()
    earning = next(s for s in wealth["skills"] if s["name"] == "Earning Power")
    assert {c["name"] for c in earning["children"]} == {"Graphs", "Dynamic Programming"}
    assert wealth["goals"][0]["serves_value"] == "Freedom"
    # custom skill, specialisation, awaken, rename
    r = client.post(f"{API}/skills", json={"attribute": "connection", "name": "Hosting friends"}, headers=h)
    assert r.status_code == 201 and r.json()["custom"]
    spec = client.post(f"{API}/skills", json={"attribute": "wealth", "name": "System Design", "parent_id": earning["id"]}, headers=h)
    assert spec.status_code == 201 and spec.json()["parent_id"] == earning["id"]
    dup = client.post(f"{API}/skills", json={"attribute": "wealth", "name": "System Design", "parent_id": earning["id"]}, headers=h)
    assert dup.status_code == 409
    community = names["Community"]["id"]
    assert client.patch(f"{API}/skills/{community}", json={"awakened": True}, headers=h).json()["undiscovered"] is False
    assert client.patch(f"{API}/skills/{community}", json={"archived": True}, headers=h).status_code == 400  # built-in
    assert client.get(f"{API}/attributes/luck", headers=h).status_code == 404


def test_pattern_only_and_private_skills(client):
    h = setup_player(client)
    onboard(client, h)
    discipline = skill_id(client, h, "character", "Discipline")
    r = client.post(f"{API}/quests", json={"title": "Be disciplined", "attribute": "character", "skill_id": discipline,
                                           "estimated_minutes": 10}, headers=h)
    assert r.status_code == 400 and r.json()["error"]["code"] == "pattern_only"
    wrong_attr = client.post(f"{API}/quests", json={"title": "x", "attribute": "health", "skill_id": discipline,
                                                    "estimated_minutes": 10}, headers=h)
    assert wrong_attr.status_code == 400
    intimacy = skill_id(client, h, "connection", "Intimacy")
    client.post(f"{API}/skills/{intimacy}/evidence", json={"kind": "reflection", "note": "A good evening"}, headers=h)
    connection = next(a for a in client.get(f"{API}/attributes", headers=h).json() if a["key"] == "connection")
    assert connection["development"] == 0 and connection["last_evidence"] is None   # private evidence never shows


def test_priorities_north_star_capacity_blocks(client):
    h = setup_player(client)
    onboard(client, h)
    r = client.patch(f"{API}/attributes/health", json={"priority": "focus"}, headers=h)
    assert r.status_code == 200 and r.json()["priority"] == "focus"
    r = client.patch(f"{API}/attributes/wisdom", json={"priority": "focus"}, headers=h)
    assert r.status_code == 409 and r.json()["error"]["code"] == "priority_limit"
    log = client.get(f"{API}/system-log", headers=h).json()
    assert any(e["code"] == "priority_changed" and e["change"] == "Grow → Focus" for e in log)
    ns = client.put(f"{API}/north-star", json={"statement": "Live well", "values": ["Health"]}, headers=h)
    assert ns.json()["values"] == ["Health"]
    cap = client.put(f"{API}/capacity", json={"weekday_minutes": 60, "weekend_minutes": 120, "wake_time": "06:30",
                                              "sleep_time": "23:00", "preferred_window": "morning"}, headers=h)
    assert cap.json()["wake_time"] == "06:30"
    b = client.post(f"{API}/protected-blocks", json={"label": "School run", "category": "relationship",
                                                     "start_time": "08:00", "end_time": "08:30", "days_of_week": [0, 1, 2, 3, 4]}, headers=h)
    assert b.status_code == 201
    bid = b.json()["id"]
    assert client.patch(f"{API}/protected-blocks/{bid}", json={"end_time": "08:45"}, headers=h).json()["end_time"] == "08:45"
    assert client.post(f"{API}/protected-blocks", json={"label": "x", "category": "work", "start_time": "09:00",
                                                        "end_time": "09:00"}, headers=h).status_code == 400
    assert client.delete(f"{API}/protected-blocks/{bid}", headers=h).status_code == 204
    assert client.delete(f"{API}/protected-blocks/{bid}", headers=h).status_code == 404


def test_goals_and_milestones(client):
    h = setup_player(client)
    onboard(client, h)
    g = client.post(f"{API}/goals", json={"title": "Run a half marathon", "attribute": "health", "skill_key": "endurance",
                                          "priority": "high", "milestones": ["10K", "16K long run"]}, headers=h).json()
    assert g["progress"] == {"done": 0, "total": 2} and g["version"] == 0
    stale = client.patch(f"{API}/goals/{g['id']}", json={"priority": "low"}, headers={**h, "If-Match": "5"})
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "version_conflict"
    g = client.patch(f"{API}/goals/{g['id']}", json={"priority": "critical"}, headers={**h, "If-Match": "0"}).json()
    assert g["priority"] == "critical" and g["version"] == 1
    ms = g["milestones"][0]["id"]
    g = client.patch(f"{API}/milestones/{ms}", json={"done": True}, headers=h).json()
    client.patch(f"{API}/milestones/{ms}", json={"done": False}, headers=h)
    client.patch(f"{API}/milestones/{ms}", json={"done": True}, headers=h)          # bonus is still once
    ledger = client.get(f"{API}/xp-ledger", headers=h).json()["items"]
    assert sum(1 for e in ledger if e["key"] == f"milestone:{ms}") == 1
    g = client.post(f"{API}/goals/{g['id']}/milestones", json={"title": "Race day"}, headers=h).json()
    assert g["progress"]["total"] == 3
    assert client.post(f"{API}/goals/{g['id']}/status", json={"status": "dormant"}, headers=h).json()["status"] == "dormant"
    bad = client.post(f"{API}/goals/{g['id']}/status", json={"status": "completed"}, headers=h)
    assert bad.status_code == 409 and bad.json()["error"]["code"] == "invalid_transition"
    client.post(f"{API}/goals/{g['id']}/status", json={"status": "active"}, headers=h)
    done = client.post(f"{API}/goals/{g['id']}/status", json={"status": "completed"}, headers=h).json()
    assert done["completed_at"]
    ach = {a["code"]: a for a in client.get(f"{API}/achievements", headers=h).json()}
    assert ach["first_goal"]["unlocked_at"]
    assert client.post(f"{API}/goals/{g['id']}/status", json={"status": "archived"}, headers=h).json()["status"] == "archived"
    assert all(x["id"] != g["id"] for x in client.get(f"{API}/goals", headers=h).json())
    # goals in all six attributes
    for attr in ["wisdom", "connection", "character", "contribution"]:
        assert client.post(f"{API}/goals", json={"title": f"A {attr} goal", "attribute": attr}, headers=h).status_code == 201
    assert {x["attribute"] for x in client.get(f"{API}/goals", headers=h).json()} == {"wealth", "wisdom", "connection", "character", "contribution"}


def test_ai_proposal_falls_back_without_a_provider(client):
    h = setup_player(client)
    onboard(client, h)
    r = client.post(f"{API}/ai/goal-proposal", json={"text": "Call my parents every week"}, headers=h).json()
    assert r["source"] == "deterministic" and r["proposal"]["attribute"] == "connection"
    assert client.get(f"{API}/goals", headers=h).json()[0]["title"] != "Call my parents every week"   # nothing saved
