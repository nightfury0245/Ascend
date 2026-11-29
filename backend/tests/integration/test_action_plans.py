from uuid import UUID

import httpx
import pytest
from alembic import command
from sqlalchemy import select, text

from app.db import models as m
from .conftest import make_quest, onboard, setup_player
from .test_core_lanes_migration import _cfg

API = "/api/v1"


def ready(client):
    h = setup_player(client)
    onboard(client, h)
    q = make_quest(client, h, title="Rewrite one CV bullet", description="Open your own CV draft.\nRewrite a real bullet.",
                   estimated_minutes=5, minimum_minutes=2, completion_criteria=["One truthful bullet saved"])
    return h, q, f"{API}/quests/{q['id']}/action-plan"


def payload(value, **overrides):
    return {"revision": value["plan"]["revision"] if value["plan"] else None,
            "quest_hash": value["suggestion"]["quest_hash"], "cue_key": "after_breakfast", **overrides}


def test_plan_roundtrip_rehearsal_export_and_remove_without_reward_or_network(client, db_factory, monkeypatch):
    h, q, path = ready(client)
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: pytest.fail("A plan must not contact a model or provider"))
    initial = client.get(path, headers=h).json()
    assert initial["plan"] is None and initial["opportunity_observed"] == "unknown"
    body = payload(initial)
    key = {**h, "Idempotency-Key": "save-plan"}
    r = client.put(path, headers=key, json=body)
    assert r.status_code == 200, r.text
    saved = r.json()
    assert saved["plan"]["first_step"] == "Open your own CV draft."
    assert saved["plan"]["rehearsed_at"] is None
    assert client.put(path, headers=key, json=body).json() == saved
    assert client.get(path, headers=h).json() == saved
    rehearsed = client.put(path, headers=h, json=payload(saved, rehearsed=True)).json()
    assert rehearsed["plan"]["rehearsed_at"] is not None
    assert client.get(API + "/me/export", headers=h).json()["quest_action_plans"][0]["quest_id"] == q["id"]
    assert client.get(f"{API}/quests/{q['id']}", headers=h).json()["status"] == "planned"
    with db_factory() as db:
        assert db.query(m.XpLedger).count() == db.query(m.Evidence).count() == db.query(m.VoiceCall).count() == 0
    assert client.delete(path + "?revision=" + rehearsed["plan"]["revision"], headers=h).json()["plan"] is None


def test_revision_conflict_and_deleted_plan_token_cannot_overwrite_recreated_plan(client):
    h, q, path = ready(client)
    first = client.put(path, headers=h, json=payload(client.get(path, headers=h).json())).json()
    assert client.put(path, headers=h, json=payload(first, cue_key="custom", cue_text="I finish my meeting")).status_code == 200
    assert client.put(path, headers=h, json=payload(first)).status_code == 409
    assert client.delete(path + "?revision=" + first["plan"]["revision"], headers=h).status_code == 409
    latest = client.get(path, headers=h).json()
    client.delete(path + "?revision=" + latest["plan"]["revision"], headers=h)
    client.put(path, headers=h, json=payload(client.get(path, headers=h).json()))
    assert client.put(path, headers=h, json=payload(first)).status_code == 409


def test_instruction_changes_require_review_but_lifecycle_changes_do_not(client):
    h, q, path = ready(client)
    saved = client.put(path, headers=h, json=payload(client.get(path, headers=h).json())).json()
    client.post(f"{API}/quests/{q['id']}/start", headers=h)
    assert client.get(path, headers=h).json()["plan"]["stale"] is False
    client.post(f"{API}/quests/{q['id']}/pause", headers=h)
    client.patch(f"{API}/quests/{q['id']}", headers=h, json={"description": "Open the revised worksheet."})
    assert client.put(path, headers=h, json=payload(saved)).status_code == 409
    current = client.get(path, headers=h).json()
    assert current["plan"]["stale"]
    revised = client.put(path, headers=h, json=payload(current)).json()
    assert revised["plan"]["first_step"] == "Open the revised worksheet."
    assert not revised["plan"]["stale"] and revised["plan"]["rehearsed_at"] is None


def test_ownership_invalid_cues_and_other_lanes(client, db_factory):
    h, q, path = ready(client)
    initial = client.get(path, headers=h).json()
    for cue in ("", " \n ", "I finish\nwork"):
        assert client.put(path, headers=h, json=payload(initial, cue_key="custom", cue_text=cue)).status_code == 422
    assert client.put(path, headers=h, json={**payload(initial), "awards_xp": True}).status_code == 422
    assert client.get(path.replace(q["id"], "00000000-0000-0000-0000-000000000000"), headers=h).status_code == 404
    with db_factory() as db:
        db.get(m.Quest, UUID(q["id"])).attribute = "workout"
        db.commit()
    assert client.put(path, headers=h, json=payload(initial)).status_code == 409
    # A valid owned lookup must not reveal another player's plan.
    with db_factory() as db:
        other = m.Player(email="other@example.com", display_name="Other", password_hash="unused", timezone="UTC")
        db.add(other); db.flush()
        db.get(m.Quest, UUID(q["id"])).player_id = other.id
        db.commit()
    assert client.get(path, headers=h).status_code == 404
    assert client.put(path, headers=h, json=payload(initial)).status_code == 404


def test_migration_refuses_plan_loss_and_quest_delete_cascades(client, db_factory, engine):
    h, q, path = ready(client)
    client.put(path, headers=h, json=payload(client.get(path, headers=h).json()))
    with pytest.raises(RuntimeError, match="no data was deleted"):
        command.downgrade(_cfg(), "0007")
    with db_factory() as db:
        db.delete(db.get(m.Quest, UUID(q["id"]))); db.commit()
        assert db.scalar(select(m.QuestActionPlan.quest_id)) is None
    command.downgrade(_cfg(), "0007")
    command.upgrade(_cfg(), "head")
    with engine.connect() as conn:
        from alembic.script import ScriptDirectory
        assert conn.scalar(text("select version_num from alembic_version")) == ScriptDirectory.from_config(_cfg()).get_current_head()
