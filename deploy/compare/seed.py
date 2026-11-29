"""Seed only the two isolated comparison apps through their real APIs; never modify the main deployment."""
import json
import os

import httpx

TITLE = "Rewrite one truthful CV bullet"
with httpx.Client(base_url="http://127.0.0.1:8000/api/v1", timeout=30) as client:
    def request(method, path, **kw):
        r = client.request(method, path, **kw)
        if not r.is_success:
            raise RuntimeError(f"Demo seed {method} {path}: HTTP {r.status_code}")
        return r.json() if r.content else None

    account = {"email": "comparison@example.com", "password": os.environ["COMPARE_DEMO_PASSWORD"],
               "device": {"kind": "web", "name": "Comparison seeder"}}
    fresh = request("GET", "/auth/status")["setup_required"]
    signed = request("POST", "/auth/setup" if fresh else "/auth/login", json={**account,
        **({"display_name": "Comparison Player", "timezone": "Asia/Kolkata"} if fresh else {})})
    client.headers["Authorization"] = "Bearer " + signed["access_token"]
    if not signed["player"]["onboarded"]:
        request("POST", "/onboarding/complete", json={
            "display_name": "Comparison Player", "timezone": "Asia/Kolkata",
            "north_star": {"statement": "Build useful skills with small real actions.", "values": ["Craft"], "aspiration": "Become interview-ready"},
            "priorities": {"career": "focus", "money": "dormant", "workout": "grow", "health": "maintain", "relationships": "maintain"},
            "capacity": {"weekday_minutes": 30, "weekend_minutes": 45, "wake_time": "07:00", "sleep_time": "23:00", "preferred_window": "evening"},
            "goals": [{"title": "Prepare for my next interview", "attribute": "career", "skill_key": "communication"}]})
    existing = request("GET", "/quests")
    q = next((q for q in existing if q["title"] == TITLE), None)
    if q is None:
        goals = request("GET", "/goals")
        q = request("POST", "/quests", json={"title": TITLE, "attribute": "career", "kind": "daily",
            "goal_id": goals[0]["id"], "estimated_minutes": 5, "minimum_minutes": 2, "difficulty": 2,
            "description": "Open your own CV draft.\nRewrite one bullet to describe your action and actual result. Keep every claim truthful; use a toy example if you prefer.",
            "expected_outcome": "One truthful result-focused CV bullet saved in your own notes.",
            "completion_criteria": ["A real action and its actual result are described", "The rewritten bullet is saved"]})
    request("POST", "/auth/logout")
    print(json.dumps({"synthetic": True, "quest_id": q["id"], "quest_title": TITLE, "fresh_account": fresh}))
