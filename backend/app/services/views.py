"""Read models: Player Status, attribute detail, insights, reflection, history, System Log, sync."""
from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.timeutil import local_date, local_day_bounds_utc, started_on, utcnow
from app.db import models as m
from app.domain import insights as ins
from app.domain import progression as pg
from app.domain.catalogue import ATTRIBUTES
from app.domain.enums import ATTRIBUTE_ORDER, LEGACY_LANE_MAP, AttributeKey, Blocker, Feel, GoalStatus, Priority, QuestOutcome
from app.domain.feedback import Adaptation
from app.domain.reflection import CompletedQuest, build_daily_summary
from app.services import character, goal_paths, goals as goals_svc, lanes as lanes_svc, return_paths
from app.services import planning, progression as prog, returning, skills as skills_svc
from app.services.common import owned
from app.services.players import get_north_star, priorities


def _level(xp: int, attribute: bool = False) -> dict:
    lv = (pg.attribute_level if attribute else pg.player_level)(xp, prog.prog_cfg())
    return {"level": lv.level, "total": xp, "into_level": lv.xp_into_level, "for_next": lv.xp_for_next}


def status(db: Session, player: m.Player, display: bool = False) -> dict:
    pp = db.get(m.PlayerProgress, player.id)
    total = pp.total_xp if pp else 0
    rank = prog.rank_status(db, player.id)
    attrs = skills_svc.attributes_overview(db, player)
    radar = [{"attribute": a["key"], "name": a["name"], "color": a["color"], "development": a["development"],
              "level": a["level"], "priority": a["priority"], "strength": a["strength"], "reach": a["reach"]} for a in attrs]
    plan = planning.today_plan(db, player)
    out = {"player": {"name": player.display_name, "title": player.title, "level": _level(total)["level"],
                      "xp": _level(total), "rank": rank.rank.value,
                      "next_rank": {"rank": rank.next_rank.value if rank.next_rank else None,
                                    "requirements": [{"label": l, "have": h, "need": n} for l, h, n in rank.requirements]}},
           "radar": radar, "emblem": character.emblem(db, player.id), "today": plan}
    if display:   # wall dashboard: no free text, no private data
        out["today"] = {"mode": plan["mode"], "daily_clear": plan["daily_clear"],
                        "items": [{"title": i["quest"]["title"], "attribute": i["quest"]["attribute"], "role": i["role"],
                                   "status": i["quest"]["status"], "start_at": i["start_at"]} for i in plan["items"]]}
        return out
    out["north_star"] = get_north_star(db, player)
    out["attributes"] = attrs
    active = db.scalars(select(m.Quest).where(m.Quest.player_id == player.id, m.Quest.status.in_(["in_progress", "paused"]))).all()
    from app.services.quests import view
    out["active_quests"] = [view(db, q) for q in active]
    out["recent_achievements"] = prog.achievements_view(db, player.id)[:5]
    out["system_messages"] = []             # nothing on Status points at what is missing
    out["next_unlock"] = next_unlock(db, player)
    from app.services.activation import view as activation_view
    out["activation"] = activation_view(db, player)
    today = local_date(player.timezone)
    paused = returning.current_break(db, player.id, today)
    out["break"] = {"ends_on": paused.ends_on.isoformat() if paused.ends_on else None} if paused else None
    out["days_shown_up"] = character.days_shown_up(db, player.id)
    out["welcome_back"] = None if paused or out["activation"] else returning.welcome_back(db, player, plan)
    out["tomorrow_ready"] = not (paused or out["activation"] or out["welcome_back"]) and planning.tomorrow_ready(player, plan)
    from app.domain.scans import SCAN_CTA
    done = {r.lane: r.status for r in db.scalars(select(m.ScanDraft).where(m.ScanDraft.player_id == player.id))}
    prio = priorities(db, player.id)
    out["scans"] = sorted(({"lane": k, "status": done.get(k, "new"), "focus": prio.get(k) == "focus",
                            "title": SCAN_CTA[k][0], "promise": SCAN_CTA[k][1]}
                           for k in ("work", "body") if prio.get(k) != "dormant"), key=lambda x: not x["focus"])
    out["lanes_upgrade"] = lanes_svc.upgrade_view(db, player)
    out["lane_suggestions"] = lanes_svc.suggestions_view(db, player)
    out["spotlight_question"] = None if paused else return_paths.question(db, player)
    out["path"] = goal_paths.current(db, player)
    out["north_star_drafts"] = north_star_drafts(db, player)
    out["planning_notice"] = player.planning_notice_seen_at is None
    out["recent_changes"] = system_log(db, player, limit=2)
    return out


def _lane_activity(db: Session, player: m.Player) -> dict[str, int]:
    """Cleared plus touched quests per lane, all time."""
    F, Q = m.QuestFeedback, m.Quest
    out: dict[str, int] = {}
    for col in (Q.attribute, Q.touches):
        for k, n in db.execute(select(col, func.count()).join(F, F.quest_id == Q.id).where(
                F.player_id == player.id, F.outcome == "cleared", col.is_not(None)).group_by(col)):
            out[k] = out.get(k, 0) + n
    return out


def north_star_drafts(db: Session, player: m.Player) -> list[str]:
    """Three first drafts after a few real quests, while there is no confirmed statement. The Player's own words come first."""
    from app.domain import north_star_draft as nsd
    if player.north_star_confirmed_at or (player.north_star_later and local_date(player.timezone) < player.north_star_later):
        return []
    ns, activity = db.get(m.NorthStar, player.id), _lane_activity(db, player)
    cleared = db.scalar(select(func.count()).select_from(m.QuestFeedback).where(m.QuestFeedback.player_id == player.id, m.QuestFeedback.outcome == "cleared"))
    if (cleared or 0) < nsd.MIN_CLEARED:
        return []
    return list(dict.fromkeys(([ns.statement] if ns else []) + nsd.drafts(activity)))[:3]


def next_unlock(db: Session, player: m.Player) -> dict | None:
    now, best = utcnow(), None
    for s in db.scalars(select(m.Skill).where(m.Skill.player_id == player.id, m.Skill.awakened_at.isnot(None),
                                              m.Skill.is_private.is_(False), m.Skill.archived_at.is_(None),
                                              m.Skill.pattern_only.is_(False))):
        r = prog.next_rule(db, s, now)
        if r and r["have"] > 0 and r["fraction"] < 1 and (best is None or r["fraction"] > best["fraction"]):
            best = r | {"skill": s.name, "skill_id": str(s.id), "attribute": s.attribute}
    return best


def attribute_detail(db: Session, player: m.Player, key: str) -> dict:
    overview = next(a for a in skills_svc.attributes_overview(db, player) if a["key"] == key)
    today = local_date(player.timezone)
    snaps = db.scalars(select(m.ProgressSnapshot).where(m.ProgressSnapshot.player_id == player.id,
                                                        m.ProgressSnapshot.attribute == key,
                                                        m.ProgressSnapshot.local_date >= today - timedelta(days=84))
                       .order_by(m.ProgressSnapshot.local_date))
    from app.services.quests import view
    quests = db.scalars(select(m.Quest).where(m.Quest.player_id == player.id, m.Quest.attribute == key,
                                              m.Quest.status.in_(["planned", "in_progress", "paused"]))
                        .order_by(m.Quest.scheduled_date.nullslast(), m.Quest.created_at.desc()).limit(30))
    return overview | {
        "skills": skills_svc.tree(db, player, key),
        "goals": goals_svc.list_goals(db, player, key, None),
        "quests": [view(db, q) for q in quests],
        "history": [{"date": s.local_date.isoformat(), "development": s.development_score, "xp": s.xp, "level": s.level} for s in snaps],
        "log": system_log(db, player, attribute=key, limit=10),
        "moves": lanes_svc.recent_moves(db, player, key),
        "touches": db.scalar(select(func.count()).select_from(m.Quest).join(m.QuestFeedback, m.QuestFeedback.quest_id == m.Quest.id).where(
            m.QuestFeedback.player_id == player.id, m.Quest.touches == key, m.QuestFeedback.outcome != "not_cleared")) or 0,
    }


def insights(db: Session, player: m.Player) -> list[dict]:
    today = local_date(player.timezone)
    prios = priorities(db, player.id)
    progress = {r.attribute: r for r in db.scalars(select(m.AttributeProgress).where(m.AttributeProgress.player_id == player.id))}
    attrs = []
    for key in [a.value for a in ATTRIBUTE_ORDER]:
        weeks = []
        for w in range(3, -1, -1):
            start, end = today - timedelta(days=7 * w + 6), today - timedelta(days=7 * w)
            weeks.append(db.scalar(select(func.count()).select_from(m.Evidence).join(m.Skill, m.Skill.id == m.Evidence.skill_id)
                                   .where(m.Evidence.player_id == player.id, m.Skill.attribute == key, m.Evidence.kind != "pattern",
                                          m.Evidence.local_date >= start, m.Evidence.local_date <= end)) or 0)
        pr = progress.get(key)
        attrs.append(ins.AttributeSnapshot(AttributeKey(key), Priority(prios.get(key, "grow")),
                                           pr.last_evidence_date if pr else None, tuple(weeks), started_on(player)))
    skills_hist = []
    now = utcnow()
    for s in db.scalars(select(m.Skill).where(m.Skill.player_id == player.id, m.Skill.awakened_at.isnot(None),
                                              m.Skill.is_private.is_(False), m.Skill.archived_at.is_(None))):
        recent = db.execute(select(m.QuestFeedback.local_date, m.QuestFeedback.outcome, m.QuestFeedback.feel)
                            .join(m.Quest, m.Quest.id == m.QuestFeedback.quest_id)
                            .where(m.Quest.skill_id == s.id, m.QuestFeedback.local_date >= today - timedelta(days=14))).all()
        nr = prog.next_rule(db, s, now) if not s.pattern_only else None
        skills_hist.append(ins.SkillHistory(str(s.id), s.name, AttributeKey(s.attribute),
                                            tuple((d, QuestOutcome(o), Feel(f)) for d, o, f in recent),
                                            float(s.estimate_ratio) if s.estimate_ratio else None, s.estimate_samples,
                                            nr["fraction"] if nr and nr["have"] > 0 else None, nr["target"] if nr else None))
    goals = []
    for g in db.scalars(select(m.Goal).where(m.Goal.player_id == player.id)):
        last = db.scalar(select(func.max(m.Quest.completed_at)).where(m.Quest.goal_id == g.id))
        last_d = last.date() if last else (g.created_at.date() if g.created_at else None)
        goals.append(ins.GoalSnapshot(str(g.id), g.title, AttributeKey(g.attribute), GoalStatus(g.status), last_d,
                                      g.target_date, sum(1 for x in g.milestones if x.done_at), len(g.milestones)))
    days = planning.history(db, player.id, today, 8)
    planned = {d.local_date: d.planned_minutes for d in db.scalars(select(m.DaySummary).where(
        m.DaySummary.player_id == player.id, m.DaySummary.local_date >= today - timedelta(days=7)))}
    cap = db.get(m.Capacity, player.id)
    found = ins.generate_insights(today, attrs, skills_hist, goals, days, planned, cap.weekday_minutes if cap else 0,
                                  prog.configs()[1])
    dismissed = {d.key for d in db.scalars(select(m.InsightDismissal).where(m.InsightDismissal.player_id == player.id,
                                                                            m.InsightDismissal.dismissed_until >= today))}
    return [{"key": i.key, "code": i.code, "tone": i.tone, "title": i.title, "explanation": i.explanation,
             "recommendation": i.recommendation, "attribute": i.attribute.value if i.attribute else None, "ref": i.ref}
            for i in found if i.key not in dismissed]


def dismiss_insight(db: Session, player: m.Player, key: str, days: int = 7) -> None:
    until = local_date(player.timezone) + timedelta(days=days)
    row = db.get(m.InsightDismissal, (player.id, key)) or m.InsightDismissal(player_id=player.id, key=key, dismissed_until=until)
    row.dismissed_until = until
    db.add(row)


def reflection(db: Session, player: m.Player, day: date) -> dict:
    rows = db.execute(select(m.Quest, m.QuestFeedback).join(m.QuestFeedback, m.QuestFeedback.quest_id == m.Quest.id)
                      .where(m.QuestFeedback.player_id == player.id, m.QuestFeedback.local_date == day)
                      .order_by(m.QuestFeedback.created_at)).all()
    completed = [CompletedQuest(q.title, AttributeKey(q.attribute), QuestOutcome(f.outcome), q.xp_awarded, f.learning) for q, f in rows]
    blockers = [Blocker(b) for _, f in rows for b in f.blockers]
    evidence = db.scalar(select(func.count()).select_from(m.Evidence).where(m.Evidence.player_id == player.id,
                                                                            m.Evidence.local_date == day)) or 0
    start, end = local_day_bounds_utc(player.timezone, day)
    adaptations = [Adaptation(d.code, d.title) for d in db.scalars(select(m.PlanningDecision).where(
        m.PlanningDecision.player_id == player.id, m.PlanningDecision.source == "feedback",
        m.PlanningDecision.occurred_at >= start, m.PlanningDecision.occurred_at < end).limit(5))]
    s = build_daily_summary(day, completed, evidence, blockers, adaptations, [])
    notes = db.get(m.DailyReflection, (player.id, day))
    xp_day = prog.xp_earned_on(db, player.id, day)
    return {"date": day.isoformat(), "headline": s.headline, "xp": xp_day,
            "completed": [{"title": c.title, "attribute": c.attribute.value, "outcome": c.outcome.value, "xp": c.xp,
                           "learning": c.learning} for c in s.completed],
            "attributes_touched": [a.value for a in s.attributes_touched], "evidence_count": s.evidence_count,
            "challenges": list(s.challenges), "learnings": list(s.learnings),
            "recommendations": list(s.recommendations),
            "notes": {"wins": notes.wins, "challenges": notes.challenges, "insight": notes.insight} if notes else None}


def save_reflection(db: Session, player: m.Player, day: date, wins: str | None, challenges: str | None, insight: str | None) -> dict:
    row = db.get(m.DailyReflection, (player.id, day)) or m.DailyReflection(player_id=player.id, local_date=day)
    row.wins, row.challenges, row.insight = wins, challenges, insight
    db.add(row)
    db.flush()
    return reflection(db, player, day)


def _recorded(db: Session, player: m.Player, *where) -> list[tuple[m.Quest, m.QuestFeedback]]:
    return db.execute(select(m.Quest, m.QuestFeedback).join(m.QuestFeedback, m.QuestFeedback.quest_id == m.Quest.id)
                      .where(m.QuestFeedback.player_id == player.id, *where).order_by(m.QuestFeedback.created_at)).all()


def _tally(rows) -> dict:
    outcomes, blockers = Counter(f.outcome for _, f in rows), Counter(b for _, f in rows for b in f.blockers)
    return {"cleared": outcomes["cleared"], "partial": outcomes["partial"], "not_cleared": outcomes["not_cleared"],
            "minutes": sum(f.actual_minutes for _, f in rows), "blockers": [{"key": k, "count": n} for k, n in blockers.most_common(3)]}


def week_review(db: Session, player: m.Player, day: date) -> dict:
    """The Monday-Sunday week holding `day`, from records only. Minutes are what the Player logged."""
    start = day - timedelta(days=day.weekday())
    end, F = start + timedelta(days=6), m.QuestFeedback
    rows = _recorded(db, player, F.local_date >= start, F.local_date <= end)
    before = _recorded(db, player, F.local_date >= start - timedelta(days=7), F.local_date < start)
    per_lane = lambda rs, lane: sum(f.actual_minutes for q, f in rs if q.attribute == lane)  # noqa: E731
    lo, hi = local_day_bounds_utc(player.timezone, start)[0], local_day_bounds_utc(player.timezone, end)[1]
    milestones = db.scalars(select(m.Milestone.title).where(m.Milestone.player_id == player.id, m.Milestone.done_at >= lo, m.Milestone.done_at < hi))
    R = m.DailyReflection
    notes = db.scalars(select(R.insight).where(R.player_id == player.id, R.local_date >= start, R.local_date <= end,
                                               R.insight.is_not(None)).order_by(R.local_date))
    return _tally(rows) | {
        "start": start.isoformat(), "end": end.isoformat(),
        "days_shown_up": sum(start <= d <= end for d in returning.counted_days(db, player.id)),
        "lanes": [{"attribute": a.value, "minutes": per_lane(rows, a.value), "previous": per_lane(before, a.value),
                   "touches": sum(q.touches == a.value and f.outcome != "not_cleared" for q, f in rows)} for a in ATTRIBUTE_ORDER],
        "kept": character.kept_moment(db, player, start), "north_star_drafts": north_star_drafts(db, player),
        "moved": [q.title for q, f in rows if f.outcome == "cleared"], "milestones": list(milestones), "carry_forward": list(notes)}


def goal_recap(db: Session, player: m.Player, goal_id: str) -> dict:
    g = owned(db, m.Goal, goal_id, player.id, "Main quest")
    nxt = db.scalars(select(m.Quest).where(m.Quest.goal_id == g.id, m.Quest.status.in_(["in_progress", "paused", "planned"]))
                     .order_by(m.Quest.status == "planned", m.Quest.scheduled_date.nullslast(), m.Quest.created_at).limit(1)).first()
    ms = next((x.title for x in g.milestones if not x.done_at), None)
    return _tally(_recorded(db, player, m.Quest.goal_id == g.id)) | {"next_quest": nxt.title if nxt else None, "next_milestone": ms}


def history_view(db: Session, player: m.Player, start: date, end: date) -> dict:
    snaps = db.scalars(select(m.ProgressSnapshot).where(m.ProgressSnapshot.player_id == player.id,
                                                        m.ProgressSnapshot.local_date >= start, m.ProgressSnapshot.local_date <= end)
                       .order_by(m.ProgressSnapshot.local_date))
    by_attr: dict[str, list] = {a.value: [] for a in ATTRIBUTE_ORDER}
    merged: dict[tuple, dict] = {}
    for s in snaps:                          # days recorded on the old five lanes are read through the map; Workout + Health = Body
        key, old = (LEGACY_LANE_MAP.get(s.attribute, s.attribute), s.local_date), s.attribute in ("workout", "health")
        e = merged.setdefault(key, {"date": s.local_date.isoformat(), "development": 0.0, "xp": 0, "level": 1})
        e["development"], e["level"] = max(e["development"], s.development_score), max(e["level"], s.level)
        e["xp"] = e["xp"] + s.xp if old else max(e["xp"], s.xp)
    for (lane, _), e in merged.items():
        by_attr[lane].append(e)
    days = db.scalars(select(m.DaySummary).where(m.DaySummary.player_id == player.id, m.DaySummary.local_date >= start,
                                                 m.DaySummary.local_date <= end).order_by(m.DaySummary.local_date))
    return {"attributes": by_attr,
            "days": [{"date": d.local_date.isoformat(), "core_planned": d.core_planned, "core_cleared": d.core_cleared,
                      "quests_recorded": d.quests_recorded, "xp": d.xp} for d in days]}


def ledger(db: Session, player: m.Player, limit: int, before_id: int | None) -> dict:
    q = select(m.XpLedger).where(m.XpLedger.player_id == player.id)
    if before_id:
        q = q.where(m.XpLedger.id < before_id)
    rows = db.scalars(q.order_by(m.XpLedger.id.desc()).limit(limit + 1)).all()
    items = [{"id": r.id, "amount": r.amount, "attribute": r.attribute, "reason": r.reason, "breakdown": r.breakdown,
              "date": r.local_date.isoformat(), "key": r.idempotency_key} for r in rows[:limit]]
    return {"items": items, "next_cursor": str(rows[limit - 1].id) if len(rows) > limit else None}


def system_log(db: Session, player: m.Player, attribute: str | None = None, limit: int = 50, before_id: int | None = None) -> list[dict]:
    q = select(m.PlanningDecision).where(m.PlanningDecision.player_id == player.id)
    if attribute:
        q = q.where(m.PlanningDecision.attribute == attribute)
    if before_id:
        q = q.where(m.PlanningDecision.id < before_id)
    return [{"id": d.id, "at": d.occurred_at.isoformat(), "attribute": d.attribute, "code": d.code, "title": d.title,
             "change": d.change, "reasons": d.reasons, "expected": d.expected, "source": d.source}
            for d in db.scalars(q.order_by(m.PlanningDecision.id.desc()).limit(min(limit, 200)))]


def changes(db: Session, player: m.Player, since: int, limit: int = 500) -> dict:
    rows = db.scalars(select(m.Event).where(m.Event.player_id == player.id, m.Event.seq > since)
                      .order_by(m.Event.seq).limit(limit)).all()
    return {"events": [{"seq": e.seq, "type": e.type, "entity": e.entity, "entity_id": e.entity_id, "payload": e.payload,
                        "at": e.created_at.isoformat()} for e in rows],
            "last_seq": rows[-1].seq if rows else since, "more": len(rows) == limit}
