from dataclasses import asdict
from uuid import UUID

import pytest
from sqlalchemy import select, text

from app.db import models as m
from app.domain import jitai
from .conftest import finish, make_quest, onboard, setup_player, skill_id

API = "/api/v1"


def ready(client):
    h = setup_player(client)
    onboard(client, h)
    return h


@pytest.mark.parametrize("lane", ["work", "money", "relationships", "body", "mind"])
def test_support_preserves_the_owned_task_and_is_replayable_without_rewards(client, db_factory, lane):
    h = ready(client)
    q = make_quest(client, h, attribute=lane, title="Save the specific artifact", estimated_minutes=5, minimum_minutes=2,
                   description="Write the actual artifact in your private notebook.", completion_criteria=["Artifact saved"])
    payload = {"trigger": "stuck", "available_minutes": 3}
    route = f"{API}/quests/{q['id']}/support"
    r = client.post(route, headers={**h, "Idempotency-Key": "same-help"}, json=payload)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["action"] == "guided_example" and out["minutes"] <= 3 and out["awards_xp"] is False
    assert "actual artifact" in str(out["steps"]) and "SQL" not in str(out)
    assert client.post(route, headers={**h, "Idempotency-Key": "same-help"}, json=payload).json() == out
    records = client.get(route, headers=h).json()
    assert len(records) == 1
    record = records[0]
    snapshot = record["context"]
    ctx = snapshot["context"]
    ctx["history"] = tuple(jitai.Attempt(**a) for a in ctx["history"])
    card = snapshot["card"]
    for k in ("regular", "small", "example", "alternate", "stretch"):
        card[k] = tuple(card[k])
    decision = asdict(jitai.decide(jitai.Context(**ctx), jitai.TaskCard(**card)))
    assert decision["context_hash"] == out["context_hash"]
    assert decision["action"] == out["action"]
    with db_factory() as db:
        assert db.query(m.XpLedger).count() == 0 and db.query(m.Evidence).count() == 0
    assert client.post(f"{API}/quests/00000000-0000-0000-0000-000000000000/support", headers=h, json=payload).status_code == 404


def test_support_withholds_for_zero_time_and_closed_quests(client):
    h = ready(client)
    q = make_quest(client, h)
    route = f"{API}/quests/{q['id']}/support"
    assert client.post(route, headers=h, json={"available_minutes": 0}).json()["action"] == "none"
    finish(client, h, q["id"])
    assert client.post(route, headers=h, json={"available_minutes": 5}).json()["action"] == "none"
    assert client.post(route, headers=h, json={"available_minutes": 5, "task_done": False}).status_code == 422


@pytest.mark.parametrize("explicit,expected", [(False, "continue"), (True, "alternate_format")])
def test_only_explicit_ratings_drive_format_changes(client, db_factory, explicit, expected):
    h = ready(client)
    sid = skill_id(client, h, "learning", "Knowledge")
    for _ in range(2):
        q = make_quest(client, h, attribute="learning", skill_id=sid, estimated_minutes=5, minimum_minutes=2)
        finish(client, h, q["id"], engagement=1, engagement_explicit=explicit, feel_explicit=False)
    q = make_quest(client, h, attribute="learning", skill_id=sid, estimated_minutes=5, minimum_minutes=2)
    result = client.post(f"{API}/quests/{q['id']}/support", headers=h, json={"available_minutes": 5}).json()
    assert result["action"] == expected and result["explicit_history_used"] == (2 if explicit else 0)
    with db_factory() as db:
        assert all(r.engagement_explicit == explicit for r in db.scalars(select(m.QuestFeedback)))


def test_generated_workout_support_adds_no_new_exercises(client, db_factory):
    h = ready(client)
    q = make_quest(client, h, attribute="body")
    with db_factory() as db:
        db.get(m.Quest, UUID(q["id"])).source = "system"
        db.commit()
    result = client.post(f"{API}/quests/{q['id']}/support", headers=h,
                         json={"trigger": "stuck", "available_minutes": 5}).json()
    assert result["action"] == "none" and result["reason"] == "saved_routine_required"


def test_migration_will_not_erase_support_audit(client, engine):
    from alembic import command
    from .test_core_lanes_migration import _cfg
    h = ready(client)
    q = make_quest(client, h)
    client.post(f"{API}/quests/{q['id']}/support", headers=h, json={"available_minutes": 5})
    with pytest.raises(RuntimeError, match="Export support decisions"):
        command.downgrade(_cfg(), "0005")
    with engine.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM support_decisions")) == 1


def test_rollup_reports_observed_feedback_and_exports_support(client):
    h = ready(client)
    q = make_quest(client, h, estimated_minutes=5, minimum_minutes=2)
    client.post(f"{API}/quests/{q['id']}/support", headers=h, json={"trigger": "smaller", "available_minutes": 2})
    finish(client, h, q["id"], actual_minutes=1, engagement=1, engagement_explicit=False)
    rollup = client.get(f"{API}/interactions/summary", headers=h).json()
    assert rollup["support_actions"] == {"small_step": 1}
    assert rollup["self_reported_minutes"] == 1 and rollup["explicit_engagement_ratings"] == []
    exported = client.get(f"{API}/me/export", headers=h).json()
    assert len(exported["support_decisions"]) == 1 and exported["quest_feedback"][0]["engagement_explicit"] is False


def test_support_checks_ownership_for_requests_and_history(client, db_factory):
    h = ready(client)
    q = make_quest(client, h)
    with db_factory() as db:
        other = m.Player(email="other@example.com", password_hash="unused", display_name="Other", timezone="UTC")
        db.add(other)
        db.flush()
        db.get(m.Quest, UUID(q["id"])).player_id = other.id
        db.commit()
    route = f"{API}/quests/{q['id']}/support"
    assert client.get(route, headers=h).status_code == 404
    assert client.post(route, headers=h, json={"available_minutes": 5}).status_code == 404


def test_first_mission_is_the_only_automatic_plan_item_and_receipt_finishes_the_tutorial(client, engine, planning_morning):
    h = ready(client)
    assert client.post(f"{API}/activation/finish", headers=h).status_code == 409
    client.put(f"{API}/scans/work", headers=h, json={"revision": 0, "data": {"outcome": "interview"}})
    route = client.post(f"{API}/scans/work/route", headers=h).json()
    accepted = client.post(f"{API}/scans/work/accept", headers=h, json={"proposal_id": route["id"]}).json()
    qid = accepted["accepted"]["quest_ids"][0]
    plan = client.get(f"{API}/plan/today", headers=h).json()
    assert [i["quest"]["id"] for i in plan["items"]] == [qid]
    result = finish(client, h, qid, actual_minutes=1)
    assert result["activation_mission"] and result["progress"]["player"]["level"]["after"] == 2
    assert client.post(f"{API}/activation/finish", headers=h).json()["stage"] == "activated"
    assert client.post(f"{API}/activation/finish", headers=h).json()["stage"] == "activated"
    assert client.get(f"{API}/status", headers=h).json()["activation"] is None
    with engine.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM interaction_events WHERE event_name='activation.target_skipped'")) == 1


def test_small_python_support_is_a_different_artifact_step_and_does_not_infer_energy(client):
    h = ready(client)
    q = make_quest(client, h, title="Python filter example", estimated_minutes=5, minimum_minutes=2,
                   description="Use [2, 5, 8] in a filter example and explain the result.", completion_criteria=["Example and explanation saved"])
    route = f"{API}/quests/{q['id']}/support"
    result = client.post(route, headers=h, json={"trigger": "smaller", "available_minutes": 2}).json()
    assert result["action"] == "small_step" and result["minutes"] == 2
    assert "greater than 6" in str(result["steps"]) and q["description"] not in result["steps"]
    assert client.get(route, headers=h).json()[0]["context"]["context"]["energy"] == "unknown"


def test_concurrent_support_retries_replay_one_occurrence(client, engine):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    h = ready(client)
    q = make_quest(client, h)
    gate = Barrier(2)
    def request(_):
        gate.wait(timeout=5)
        return client.post(f"{API}/quests/{q['id']}/support", headers={**h, "Idempotency-Key": "concurrent-help"},
                           json={"trigger": "stuck", "available_minutes": 5})
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(request, range(2)))
    assert all(r.status_code == 200 for r in responses)
    assert responses[0].json()["occurrence_id"] == responses[1].json()["occurrence_id"]
    with engine.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM support_decisions")) == 1
