"""Activation correction (docs/vision/ACTIVATION_CORRECTION_2026-11-10.md): setup is not progress."""
import base64
import io
import json
import uuid
import zipfile
from datetime import date, datetime, timezone

import httpx
import pytest
from sqlalchemy import text

from app.ai import gateway
from app.core.config import Settings, get_settings
from app.db import models as m
from app.main import app
from app.services import corrections

from .conftest import finish, make_quest, onboard, setup_player, skill_id

API = "/api/v1"


def _ready(client):
    h = setup_player(client)
    onboard(client, h)
    return h


def _xp(client, h) -> int:
    return client.get(f"{API}/status", headers=h).json()["player"]["xp"]["total"]


def _count(engine, sql, **kw) -> int:
    with engine.connect() as c:
        return c.execute(text(sql), kw).scalar()


def _ai(content):
    s = Settings(ai_enabled=True, ai_base_url="http://ai.local/v1", ai_model="test-model", ai_api_key="k",
                 ai_timeout_seconds=1, ai_max_tokens=256)
    app.dependency_overrides[get_settings] = lambda: s

    def post(url, **kw):
        body = {"choices": [{"message": {"content": json.dumps(content)}}], "usage": {}}
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))
    return post


@pytest.fixture
def no_overrides():
    yield
    app.dependency_overrides.clear()


# ---------------------------------------------------------------- reward policy

def test_started_then_not_cleared_earns_nothing_and_is_not_evidence(client, engine):
    h = _ready(client)
    before = client.get(f"{API}/status", headers=h).json()
    q = make_quest(client, h, estimated_minutes=10, minimum_minutes=5, difficulty=1,
                   skill_id=skill_id(client, h, "career", "Knowledge"))
    client.post(f"{API}/quests/{q['id']}/start", headers=h)
    r = finish(client, h, q["id"], outcome="not_cleared", actual_minutes=1, blockers=["not_enough_time"])
    assert r["xp"]["amount"] == 0 and r["evidence"] is None and r["skill_changes"] == []
    assert r["progress"]["player"]["level"] == {"before": 1, "after": 1}
    after = client.get(f"{API}/status", headers=h).json()
    assert after["player"]["xp"] == before["player"]["xp"] and after["radar"] == before["radar"]
    assert _count(engine, "SELECT count(*) FROM evidence") == 0
    assert _count(engine, "SELECT coalesce(sum(amount), 0) FROM xp_ledger") == 0
    career = next(a for a in after["attributes"] if a["key"] == "career")
    assert career["last_evidence"] is None


def test_setup_started_or_abandoned_or_completed_earns_nothing(client, engine):
    h = _ready(client)
    radar = client.get(f"{API}/status", headers=h).json()["radar"]
    # abandon a scan half-way, skip another
    client.put(f"{API}/scans/career", json={"revision": 0, "data": {"note": "half done"}}, headers=h)
    client.post(f"{API}/scans/workout/skip", headers=h)
    # finish the Career scan and accept its route: still setup
    client.put(f"{API}/scans/career", json={"revision": 1, "data": {"outcome": "interview"}}, headers=h)
    route = client.post(f"{API}/scans/career/route", headers=h).json()
    assert client.post(f"{API}/scans/career/accept", json={"proposal_id": route["id"]}, headers=h).status_code == 200
    client.patch(f"{API}/me", json={"planning_notice_seen": True}, headers=h)
    assert _xp(client, h) == 0
    assert _count(engine, "SELECT count(*) FROM evidence") == 0
    assert _count(engine, "SELECT count(*) FROM xp_ledger") == 0
    st = client.get(f"{API}/status", headers=h).json()
    assert st["player"]["level"] == 1 and st["radar"] == radar
    # every setup step is in the ledger as setup, never as a quest attempt
    with engine.connect() as c:
        rows = c.execute(text("SELECT event_name, event_class FROM interaction_events ORDER BY sequence")).all()
    assert [r[0] for r in rows] == ["setup.scan_skipped", "setup.route_drafted", "setup.route_accepted", "setup.notice_dismissed"]
    assert {r[1] for r in rows} == {"setup"}


# ---------------------------------------------------------------- home screen routing

def test_career_focus_gets_one_scan_card_and_its_route_becomes_the_first_mission(client):
    h = _ready(client)
    act = client.get(f"{API}/status", headers=h).json()["activation"]
    assert act["scan"] == {"lane": "career", "title": "Scan your Career", "promise": "Unlock a focused route and a first useful mission.",
                           "status": "new"}
    client.put(f"{API}/scans/career", json={"revision": 0, "data": {"outcome": "portfolio"}}, headers=h)
    route = client.post(f"{API}/scans/career/route", headers=h).json()
    client.post(f"{API}/scans/career/accept", json={"proposal_id": route["id"]}, headers=h)
    act = client.get(f"{API}/status", headers=h).json()["activation"]
    # the scan started no timer: the route's real action is offered, not started
    assert act["scan"] is None and act["stage"] == "mission_selected"
    assert act["mission"]["title"] == "Publish one small portfolio change" and act["quest"]["status"] == "planned"
    assert act["quest"]["started_at"] is None


def test_workout_focus_gets_scan_your_body(client):
    h = setup_player(client)
    onboard(client, h, priorities={"money": "grow", "career": "grow", "relationships": "maintain", "workout": "focus", "health": "grow"})
    s = client.get(f"{API}/status", headers=h).json()
    assert s["activation"]["scan"]["title"] == "Scan your Body"
    assert [x["lane"] for x in s["scans"] if x["focus"]] == ["workout"]


@pytest.mark.parametrize("outcome,minutes,level", [("cleared", 10, 2), ("partial", 10, 1),
                                                     ("not_cleared", 10, 1), ("cleared", 1, 2)])
def test_first_real_mission_reaches_level_two_only_after_valid_clear(client, engine, outcome, minutes, level):
    h = _ready(client)
    client.put(f"{API}/scans/career", json={"revision": 0, "data": {"outcome": "interview"}}, headers=h)
    route = client.post(f"{API}/scans/career/route", headers=h).json()
    client.post(f"{API}/scans/career/accept", json={"proposal_id": route["id"]}, headers=h)
    quest = client.get(f"{API}/status", headers=h).json()["activation"]["quest"]
    client.post(f"{API}/quests/{quest['id']}/start", headers=h)
    receipt = finish(client, h, quest["id"], outcome=outcome, actual_minutes=minutes,
                     blockers=["not_enough_time"] if outcome != "cleared" else [])
    assert receipt["progress"]["player"]["level"]["after"] == level
    bonus = [b for b in receipt["bonuses"] if b["kind"] == "first_clear"]
    assert bool(bonus) == (level == 2)
    assert receipt["daily_clear"] is False
    if level == 2:
        assert receipt["xp"]["amount"] + bonus[0]["amount"] == 100
        assert _count(engine, "SELECT count(*) FROM xp_ledger WHERE idempotency_key = 'activation:first_clear'") == 1
        assert client.post(f"{API}/quests/{quest['id']}/complete", headers=h,
                           json={"outcome": "cleared", "actual_minutes": 10, "feel": "right", "engagement": 4}).status_code == 409
        assert _xp(client, h) == 100


def test_retired_setup_quests_cannot_be_started_or_completed(client, db_factory):
    h = _ready(client)
    quest = make_quest(client, h)
    with db_factory() as db:
        db.get(m.Quest, uuid.UUID(quest["id"])).template_key = "activation.health"
        db.commit()
    assert client.post(f"{API}/quests/{quest['id']}/start", headers=h).status_code == 409
    assert client.post(f"{API}/quests/{quest['id']}/complete", headers=h,
                       json={"outcome": "cleared", "actual_minutes": 10, "feel": "right", "engagement": 4}).status_code == 409
    assert _xp(client, h) == 0


# ---------------------------------------------------------------- Career scan: automatic AI Director or fallback

def test_choosing_an_outcome_drafts_with_the_director_automatically(client, engine, monkeypatch, no_overrides):
    h = _ready(client)
    client.put(f"{API}/scans/career", json={"revision": 0, "data": {"outcome": "interview", "note": "Python"}}, headers=h)
    monkeypatch.setattr(gateway.httpx, "post", _ai({
        "summary": "Interview prep for backend roles.", "milestones": ["Story bank"],
        "quests": [{"title": "Answer one system design question out loud", "description": "Two minutes, timed.",
                    "minutes": 10, "criteria": ["Timed answer given"]}]}))
    route = client.post(f"{API}/scans/career/route", headers=h).json()
    assert route["source"] == "ai" and route["quests"][0]["description"] == "Two minutes, timed."
    with engine.connect() as c:
        ctx = c.execute(text("SELECT context FROM interaction_events WHERE event_name = 'setup.route_drafted'")).scalar()
    assert ctx == {"lane": "career", "route_source": "ai", "outcome": "interview", "has_cv": "false", "has_note": "true"}

    # a setup task as the first mission is refused: the rules route stands, without asking the player anything
    monkeypatch.setattr(gateway.httpx, "post", _ai({"summary": "x", "milestones": ["y"],
                                                    "quests": [{"title": "Name your next skill", "minutes": 10, "criteria": ["Named"]}]}))
    route = client.post(f"{API}/scans/career/route", headers=h).json()
    assert route["source"] == "rules" and route["fallback_reason"] == "ai_unavailable"
    assert route["quests"][0]["title"] == "Give one timed interview answer"


def test_planner_switch_and_one_time_notice(client, engine, monkeypatch, no_overrides):
    h = _ready(client)
    assert client.get(f"{API}/status", headers=h).json()["planning_notice"] is True
    me = client.patch(f"{API}/me", json={"planning_notice_seen": True}, headers=h).json()
    assert me["planning_notice_pending"] is False and client.get(f"{API}/status", headers=h).json()["planning_notice"] is False
    client.patch(f"{API}/me", json={"planning_notice_seen": True}, headers=h)   # once only
    assert _count(engine, "SELECT count(*) FROM interaction_events WHERE event_name = 'setup.notice_dismissed'") == 1

    assert client.patch(f"{API}/me", json={"planner_uses_profile": False}, headers=h).json()["planner_uses_profile"] is False
    monkeypatch.setattr(gateway.httpx, "post", _ai({"summary": "x", "milestones": [], "quests": []}))
    client.put(f"{API}/scans/career", json={"revision": 0, "data": {"outcome": "learn_skill"}}, headers=h)
    route = client.post(f"{API}/scans/career/route", headers=h).json()
    assert route["source"] == "rules" and route["fallback_reason"] == "ai_off"
    assert _count(engine, "SELECT count(*) FROM ai_requests") == 0   # nothing was sent


# ---------------------------------------------------------------- CV: derived skills only, removable

def _docx(text_: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", f"<w:document><w:body><w:p><w:r><w:t>{text_}</w:t></w:r></w:p></w:body></w:document>")
    return buf.getvalue()


def test_cv_keeps_only_derived_skills_and_can_be_removed(client, engine):
    h = _ready(client)
    for name, raw in (("cv.txt", b"Backend engineer: Python, SQL and Docker. Phone 555-0100."),
                      ("cv.docx", _docx("Backend engineer: Python, SQL and Docker. Phone 555-0100."))):
        v = client.post(f"{API}/scans/career/cv", headers=h,
                        json={"filename": name, "content_base64": base64.b64encode(raw).decode()}).json()
        assert v["cv"]["filename"] == name and v["cv"]["skills"] == ["Python", "Docker", "SQL"]   # catalogue order
    with engine.connect() as c:
        rows = c.execute(text("SELECT skills, deleted_at IS NULL FROM career_sources ORDER BY created_at")).all()
        cols = {r[0] for r in c.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name = 'career_sources'"))}
    assert [r[1] for r in rows] == [False, True]          # a new CV replaces the old one
    assert not cols & {"text", "content", "raw"} and "555-0100" not in str(rows)
    assert client.post(f"{API}/scans/career/cv", headers=h, json={"filename": "cv.exe", "content_base64": "QUJD"}).status_code == 400
    assert client.delete(f"{API}/scans/career/cv", headers=h).json()["cv"] is None
    assert _count(engine, "SELECT count(*) FROM career_sources WHERE deleted_at IS NULL") == 0
    assert _count(engine, "SELECT count(*) FROM interaction_events WHERE event_name IN ('setup.cv_added', 'setup.cv_removed')") == 3


def test_cv_pdf_is_read_when_the_server_can(client):
    pytest.importorskip("pypdf")
    stream = b"BT /F1 12 Tf 72 720 Td (Skills: Python and Kubernetes) Tj ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>stream\n%s\nendstream" % (len(stream), stream), b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (i, o)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % x for x in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    h = _ready(client)
    v = client.post(f"{API}/scans/career/cv", headers=h, json={"filename": "cv.pdf", "content_base64": base64.b64encode(out).decode()})
    assert v.status_code == 200, v.text
    assert v.json()["cv"]["skills"] == ["Python", "Kubernetes"]


# ---------------------------------------------------------------- telemetry boundary

def test_clients_cannot_forge_server_setup_events(client, engine):
    h = _ready(client)
    ev = {"event_id": str(uuid.uuid4()), "session_id": str(uuid.uuid4()), "sequence": 1, "result": "accepted",
          "occurred_at": datetime.now(timezone.utc).isoformat(), "screen_id": "status"}
    assert client.post(f"{API}/interactions", headers=h, json=ev | {"event_name": "setup.route_accepted"}).status_code == 400
    r = client.post(f"{API}/interactions", headers=h, json=ev | {"event_name": "setup.scan_opened", "cta_id": "scan_career",
                                                                  "context": {"lane": "career"}})
    assert r.status_code == 200 and r.json()["stage"] == "initialized"   # opening a scan is not a step of a quest
    assert _count(engine, "SELECT event_class FROM interaction_events") == "setup"


# ---------------------------------------------------------------- correcting the erroneous award

def _erroneous_award(db_factory, client, h):
    """Recreate what the first-player test saw: the retired setup mission, started, not cleared, +10 XP and evidence."""
    with db_factory() as db:
        p = db.query(m.Player).one()
        skill = db.query(m.Skill).filter_by(player_id=p.id, attribute="career", key="knowledge").one()
        now = datetime.now(timezone.utc)
        q = m.Quest(player_id=p.id, kind="daily", title="Name your next skill", attribute="career", skill_id=skill.id,
                    difficulty=1, estimated_minutes=10, minimum_minutes=3, status="done", outcome="not_cleared",
                    started_at=now, completed_at=now, xp_awarded=10, source="system", template_key="activation.career")
        db.add(q)
        db.flush()
        db.add(m.XpLedger(player_id=p.id, idempotency_key=f"quest:{q.id}:completion", amount=10, attribute="career",
                          quest_id=q.id, skill_id=skill.id, reason=q.title, occurred_at=now, local_date=date.today()))
        db.add(m.Evidence(player_id=p.id, skill_id=skill.id, kind="quest", quest_id=q.id, occurred_at=now,
                          local_date=date.today(), outcome="not_cleared", difficulty=1, verified=True, idempotency_key=f"quest:{q.id}"))
        p.activation_quest_id, p.activation_stage = q.id, "outcome_recorded"
        db.flush()   # the factory doesn't autoflush; recompute must see the award
        from app.services import progression as prog
        prog.recompute(db, p, date.today())
        db.commit()
        return str(q.id)


def test_correction_offsets_the_award_once_and_keeps_history(client, engine, db_factory):
    h = _ready(client)
    qid = _erroneous_award(db_factory, client, h)
    assert _xp(client, h) == 10
    for run in range(2):
        with db_factory() as db:
            result = corrections.reverse_setup_awards(db)
            db.commit()
        assert result["xp_reversed"] == (10 if run == 0 else 0), result
    with engine.connect() as c:
        rows = c.execute(text("SELECT idempotency_key, amount FROM xp_ledger ORDER BY id")).all()
        assert [r[1] for r in rows] == [10, -10]                     # the original award is kept, offset once
        assert rows[1][0] == f"reversal:quest:{qid}:completion"
        assert c.execute(text("SELECT verified FROM evidence")).scalar() is False
        assert c.execute(text("SELECT count(*) FROM planning_decisions WHERE code = 'reward_correction'")).scalar() == 1
        assert c.execute(text("SELECT total_xp FROM player_progress")).scalar() == 0
    st = client.get(f"{API}/status", headers=h).json()
    assert st["player"]["xp"]["total"] == 0
    assert next(a for a in st["attributes"] if a["key"] == "career")["last_evidence"] is None
    # the receipt can explain it
    q = st["activation"]["quest"]
    assert q["id"] == qid and q["xp_correction"] == {"amount": -10, "reason": corrections.REASON}
    ledger = client.get(f"{API}/xp-ledger", headers=h).json()["items"]
    assert ledger[0]["amount"] == -10


def test_a_negative_ledger_row_needs_a_reversal_key(db_factory):
    from sqlalchemy.exc import IntegrityError
    with db_factory() as db:
        p = m.Player(email="x@example.com", password_hash="x", display_name="X", timezone="UTC")
        db.add(p)
        db.flush()
        db.add(m.XpLedger(player_id=p.id, idempotency_key="quest:x:completion", amount=-5, reason="x",
                          occurred_at=datetime.now(timezone.utc), local_date=date.today()))
        with pytest.raises(IntegrityError):
            db.flush()


# ---------------------------------------------------------------- migration 0005

def test_migration_0005_maps_old_career_drafts_and_is_reversible(client, engine):
    from alembic import command

    from .test_core_lanes_migration import _cfg
    h = _ready(client)
    cfg = _cfg()
    try:
        command.downgrade(cfg, "0004")
        with engine.begin() as c:
            pid = c.execute(text("SELECT id FROM players")).scalar()
            c.execute(text("""INSERT INTO scan_drafts (player_id, lane, revision, catalogue_version, data, status, proposal)
                              VALUES (:p, 'career', 3, 'scan-v1', :d, 'draft', '{"id": "old"}')"""),
                      {"p": pid, "d": json.dumps({"path": "backend", "outcome": "career_switch", "share_note": True,
                                                  "also_path": "frontend", "tags": ["Rust"], "note": "kept"})})
        command.upgrade(cfg, "head")
        with engine.connect() as c:
            data, version, proposal = c.execute(text("SELECT data, catalogue_version, proposal FROM scan_drafts")).one()
        assert data == {"path": "backend", "outcome": "job_search", "note": "kept"} and version == "scan-v2" and proposal is None
        assert client.get(f"{API}/scans/career", headers=h).json()["missing"] == []
        command.downgrade(cfg, "0004")
        with engine.connect() as c:
            data, version, proposal = c.execute(text("SELECT data, catalogue_version, proposal FROM scan_drafts")).one()
        assert data["outcome"] == "career_switch" and data["tags"] == ["Rust"] and data["share_note"] is True
        assert version == "scan-v1" and proposal == {"id": "old"}
    finally:
        command.upgrade(cfg, "head")


def test_migration_refuses_to_delete_live_corrections(client, engine, db_factory):
    from alembic import command
    from .test_core_lanes_migration import _cfg
    h = _ready(client)
    _erroneous_award(db_factory, client, h)
    with db_factory() as db:
        corrections.reverse_setup_awards(db)
        db.commit()
    with pytest.raises(RuntimeError, match="No data was deleted"):
        command.downgrade(_cfg(), "0004")
    assert _xp(client, h) == 0
    assert _count(engine, "SELECT count(*) FROM xp_ledger WHERE idempotency_key LIKE 'reversal:%'") == 1
