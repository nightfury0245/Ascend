"""Work & Contribution and Body scans: server-synced drafts, candidate routes, and player-approved acceptance."""
from __future__ import annotations

import base64
import binascii
import hashlib
import io
import re
import uuid
import zipfile

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.gateway import propose_scan_route
from app.core.config import Settings
from app.core.errors import ApiError
from app.core.timeutil import local_date, utcnow
from app.db import models as m
from app.domain import scans as sc
from app.services import activation, planning, quests as quests_svc
from app.services.common import log_decision
from app.services.players import _slug, create_goal_record, get_capacity


def _lane(lane: str) -> str:
    lane = sc.LANE_ALIASES.get(lane, lane)
    if lane not in sc.LANES:
        raise ApiError(404, "not_found", "There is no scan for that lane.")
    return lane


def _row(db: Session, player: m.Player, lane: str, lock: bool = False) -> m.ScanDraft | None:
    q = select(m.ScanDraft).where(m.ScanDraft.player_id == player.id, m.ScanDraft.lane == lane)
    return db.scalars(q.with_for_update() if lock else q).first()


def _cv(db: Session, player: m.Player) -> m.CareerSource | None:
    return db.scalars(select(m.CareerSource).where(m.CareerSource.player_id == player.id,
                                                   m.CareerSource.deleted_at.is_(None))).first()


def view(db: Session, player: m.Player, lane: str) -> dict:
    lane = _lane(lane)
    r = _row(db, player, _lane(lane))
    data = r.data if r else {}
    cv = _cv(db, player) if lane == "work" else None
    return {"cv": {"filename": cv.filename, "skills": cv.skills, "added_at": cv.created_at.isoformat()} if cv else None,
            "ai_enabled": player.planner_uses_profile,
            "lane": lane, "status": r.status if r else "new", "revision": r.revision if r else 0, "data": data,
            "catalogue_version": r.catalogue_version if r else sc.CATALOGUE_VERSION, "missing": sc.missing(lane, data),
            "capacity": {"weekday_minutes": get_capacity(db, player)["weekday_minutes"]},
            "proposal": r.proposal if r else None, "accepted": r.accepted if r else None,
            "updated_at": r.updated_at.isoformat() if r and r.updated_at else None}


def save(db: Session, player: m.Player, lane: str, data: dict, revision: int) -> dict:
    """Replace the draft if `revision` is the one the client last saw; otherwise 409 with the server copy."""
    lane = _lane(lane)
    err = sc.validate_draft(_lane(lane), data)
    if err:
        raise ApiError(400, "invalid_scan", err[0].upper() + err[1:] + ".")
    clean = {k: v for k, v in data.items() if v is not None}
    if "tags" in clean:
        clean["tags"] = [t.strip() for t in clean["tags"]]
    r = _row(db, player, lane, lock=True)
    current = r.revision if r else 0
    if revision != current:
        raise ApiError(409, "draft_conflict", "This scan changed on another device. Choose which version to keep.",
                       revision=current, data=r.data if r else {})
    if r is None:
        r = m.ScanDraft(player_id=player.id, lane=lane, catalogue_version=sc.CATALOGUE_VERSION)
        db.add(r)
    r.data, r.revision = clean, current + 1
    if r.status == "skipped":
        r.status = "draft"
    db.flush()
    return view(db, player, lane)


def skip(db: Session, player: m.Player, lane: str) -> dict:
    lane = _lane(lane)
    r = _row(db, player, _lane(lane), lock=True)
    if r is None:
        r = m.ScanDraft(player_id=player.id, lane=lane, catalogue_version=sc.CATALOGUE_VERSION)
        db.add(r)
    if r.status != "completed":
        r.status = "skipped"
    db.flush()
    activation.record_server(db, player, "setup.scan_skipped", "scan", context={"lane": lane})
    return view(db, player, lane)


def propose(db: Session, player: m.Player, settings: Settings, lane: str) -> dict:
    """A candidate route from the saved draft. Career goes to the AI Director by default, with the rules route as
    the automatic fallback; the player never chooses a mode. Workout stays rules-only (health data never goes to AI)."""
    lane = _lane(lane)
    r = _row(db, player, _lane(lane), lock=True)
    data = r.data if r else {}
    need = sc.missing(lane, data)
    if r is None or need:
        raise ApiError(400, "scan_incomplete", f"Choose your {need[0] if need else 'answers'} first.")
    cv = _cv(db, player) if lane == "work" else None
    capacity = get_capacity(db, player)
    day = local_date(player.timezone)
    available = capacity["weekend_minutes" if day.weekday() >= 5 else "weekday_minutes"]
    checkin = db.get(m.DailyCheckin, (player.id, day))
    if checkin and checkin.focus_minutes is not None:
        available = min(available, checkin.focus_minutes)
    if checkin and checkin.requested_mode == "rest":
        available = 0
    if available < 2:
        raise ApiError(409, "no_capacity", "No quest fits your available time today. Your scan is saved; rest or update your time in Player.")
    rules = sc.build_route(lane, data, available, cv.skills if cv else None)
    route = rules
    if lane == "work":
        if not player.planner_uses_profile:
            route = rules | {"fallback_reason": "ai_off"}
        else:
            # structured answers only: the CV's derived skill list, never its text
            snapshot = {k: data[k] for k in ("outcome", "note", "path", "skills") if data.get(k)}
            if cv and cv.skills:
                snapshot["cv_skills"] = cv.skills
            route = propose_scan_route(db, settings, player.id, snapshot, rules) or (rules | {"fallback_reason": "ai_unavailable"})
    route = route | {"id": str(uuid.uuid4()), "draft_revision": r.revision}
    r.proposal = route
    db.flush()
    activation.record_server(db, player, "setup.route_drafted", "scan", context={
        "lane": lane, "route_source": route["source"], **({"outcome": data["outcome"], "has_cv": str(bool(cv)).lower(),
                                                          "has_note": str(bool(data.get("note"))).lower()} if lane == "work" else {})})
    return route


# ---------------------------------------------------------------- CV (DATA-DOMAIN-SCANS-001 source ingest)

MAX_CV_BYTES = 10_000_000   # designed CVs with photos run past 2 MB
CV_SUMMARY_VERSION = "cv-skills-v1"


def _cv_text(filename: str, raw: bytes) -> str:
    """Plain text from a PDF, DOCX or text file. Read once, in memory; nothing here is stored."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext in ("txt", "md"):
        return raw.decode("utf-8", errors="replace")
    if ext == "docx":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if z.getinfo("word/document.xml").file_size > 20_000_000:   # zip bomb guard: the text part of a real CV is far smaller
                    raise ApiError(400, "invalid_cv", "That document is too large to read.")
                xml = z.read("word/document.xml").decode("utf-8", errors="replace")
        except (zipfile.BadZipFile, KeyError) as exc:
            raise ApiError(400, "invalid_cv", "That doesn't look like a Word document.") from exc
        return re.sub(r"<[^>]+>", " ", xml.replace("</w:p>", "\n"))
    if ext == "pdf":
        try:
            from pypdf import PdfReader
            from pypdf.errors import PdfReadError
        except ImportError as exc:   # the server image predates the dependency
            raise ApiError(400, "invalid_cv", "PDF reading isn't available on this server yet. Try a Word or text file.") from exc
        try:
            return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(raw)).pages[:10])
        except (PdfReadError, ValueError, KeyError, TypeError) as exc:
            raise ApiError(400, "invalid_cv", "That PDF couldn't be read.") from exc
    raise ApiError(400, "invalid_cv", "Upload a PDF, Word (.docx) or text file.")


def add_cv(db: Session, player: m.Player, filename: str, content_base64: str) -> dict:
    """Keep only the skills a CV mentions, with its hash for provenance. The file and text are discarded."""
    try:
        raw = base64.b64decode(content_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ApiError(400, "invalid_cv", "The file didn't arrive intact. Try again.") from exc
    if not raw or len(raw) > MAX_CV_BYTES:
        raise ApiError(400, "invalid_cv", "Upload a file under 10 MB.")
    skills = sc.cv_skills(_cv_text(filename, raw))
    old = _cv(db, player)
    if old is not None:
        old.deleted_at = utcnow()
    db.add(m.CareerSource(player_id=player.id, filename=filename.strip()[:120] or "CV", skills=skills,
                          source_hash=hashlib.sha256(raw).hexdigest(), summary_version=CV_SUMMARY_VERSION))
    db.flush()
    activation.record_server(db, player, "setup.cv_added", "scan", context={"lane": "work", "has_cv": "true"})
    return view(db, player, "work")


def remove_cv(db: Session, player: m.Player) -> dict:
    cv = _cv(db, player)
    if cv is not None:
        cv.deleted_at, cv.skills = utcnow(), []   # removal blocks further planner/AI use of the derived list
        db.flush()
        activation.record_server(db, player, "setup.cv_removed", "scan", context={"lane": "work", "has_cv": "false"})
    return view(db, player, "work")


def _existing_children(db: Session, player: m.Player, lane: str, parent_key: str) -> set[str]:
    """Specialisations already created (a redone scan must not add the same child skill twice)."""
    return set(db.scalars(select(m.Skill.key).where(m.Skill.player_id == player.id, m.Skill.attribute == lane,
                                                    m.Skill.key.like(f"{parent_key}.%"))).all())


def accept(db: Session, player: m.Player, lane: str, body: dict) -> dict:
    """Create exactly what the player approved: the lane goal and quests, plus any candidate they ticked."""
    lane = _lane(lane)
    r = _row(db, player, _lane(lane), lock=True)
    p = r.proposal if r else None
    if p is None or body["proposal_id"] != p["id"]:
        raise ApiError(409, "proposal_stale", "That route is out of date. Review the latest one.")
    if r.accepted and r.accepted.get("proposal_id") == p["id"]:
        return view(db, player, lane)          # a retried tap: never create twice
    if p["draft_revision"] != r.revision:
        raise ApiError(409, "proposal_stale", "Your answers changed after this route was drafted. Review the new one.")

    quests_in = [q for i, q in enumerate(p["quests"]) if i not in set(body.get("drop", []))]
    if not quests_in:
        raise ApiError(400, "invalid_route", "Keep at least one quest.")
    for edit in body.get("edits", []):
        i = edit["index"]
        if not 0 <= i < len(p["quests"]):
            raise ApiError(400, "invalid_route", "Unknown quest.")
        q = p["quests"][i]
        if edit.get("title"):
            q["title"] = edit["title"][:160]
        if edit.get("minutes"):
            q["minutes"], q["minimum_minutes"] = edit["minutes"], min(edit["minutes"], max(2, edit["minutes"] // 2))

    g = p["goal"]
    have = _existing_children(db, player, lane, g["skill_key"])
    goal = create_goal_record(db, player, {
        "title": (body.get("goal_title") or g["title"])[:160], "attribute": lane, "skill_key": g["skill_key"],
        "specialisations": [s for s in g["specialisations"] if f"{g['skill_key']}.{_slug(s)}" not in have], "milestones": g["milestones"],
        "why": p["summary"][:1000], "priority": "high"})
    skill = db.get(m.Skill, goal.skill_id) if goal.skill_id else None
    today = local_date(player.timezone)
    made = []
    for i, q in enumerate(quests_in):
        made.append(quests_svc.create(db, player, {
            "kind": "daily" if i == 0 else "side", "title": q["title"], "description": q["description"],
            "expected_outcome": "; ".join(q["criteria"])[:1000],
            "completion_criteria": q["criteria"], "attribute": lane, "skill_id": str(skill.id) if skill else None,
            "goal_id": str(goal.id), "difficulty": 2, "estimated_minutes": q["minutes"],
            "minimum_minutes": q["minimum_minutes"], "scheduled_date": today if i == 0 else None,
            "source": "ai" if p["source"] == "ai" else "system"})["id"])

    candidates = []
    for key, attr, ok in (("money_candidate", "money", body.get("money")), ("health_candidate", "body", body.get("health"))):
        c = p.get(key)
        if ok and c:   # only an explicit tick creates a cross-lane draft; nothing hidden otherwise
            cg = create_goal_record(db, player, {"title": c["title"], "attribute": attr, "why": c["reason"], "status": "draft"})
            candidates.append({"lane": attr, "goal_id": str(cg.id)})

    r.status, r.accepted = "completed", {"proposal_id": p["id"], "goal_id": str(goal.id), "quest_ids": made,
                                         "candidates": candidates, "at": utcnow().isoformat()}
    first = db.get(m.Quest, uuid.UUID(made[0]))
    activation.on_route_accepted(db, player, first)
    activation.record_server(db, player, "setup.route_accepted", "scan", context={"lane": lane, "route_source": p["source"]},
                             subject=("goal", goal.id))
    log_decision(db, player.id, code=f"{lane}_scan", source="user", attribute=lane,
                 title=f"{'Work & Contribution' if lane == 'work' else 'Body'} route set: {goal.title}",
                 reasons=[p["summary"]] + (["Drafted with the AI Director, approved by you"] if p["source"] == "ai" else []),
                 ref_type="goal", ref_id=goal.id)
    db.flush()
    planning.generate(db, player, utcnow(), replan=True)
    return view(db, player, lane)
