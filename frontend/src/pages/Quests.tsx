import { useEffect, useState } from "react";
import { Link, Navigate, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, issues } from "../api/client";
import { useGoals, usePlan, useQuests, useRefreshAll, useStatus } from "../api/hooks";
import { ATTR_ORDER } from "../api/types";
import { GoalForm } from "../components/GoalForm";
import { QuestRow } from "../components/QuestRow";
import { TomorrowCard } from "../components/Returning";
import { useQuestFlow } from "../flows/QuestFlow";
import { ATTR, Glyph, Seg, Win, acStyle, fmtTime, useToast } from "../components/ui";
import { MODE_LABEL, PathCard } from "./Status";
import { DailyPracticeCard } from "./Practice";
import { BuiltForYou } from "./QuestBuilder";

const TABS = [["today", "Today"], ["next", "Coming up"], ["library", "Library"], ["main", "Main quests"]] as const;

export default function QuestsPage() {
  const { tab = "today" } = useParams();
  const [params] = useSearchParams();
  const flow = useQuestFlow();
  if (tab === "new") return <NewRedirect onOpen={() => flow.create()} />;
  if (tab === "main" && params.get("goal")) return <Navigate to={`/path/${params.get("goal")}`} replace />;
  if (tab !== "all" && !TABS.some(([t]) => t === tab)) return <Navigate to="/quests" replace />;
  return (
    <>
      <div className="topbar"><h1 className="h1">Quests</h1></div>
      <nav className="tabs" aria-label="Quest views">{TABS.map(([t, l]) => <Link key={t} to={t === "today" ? "/quests" : `/quests/${t}`} aria-current={tab === t ? "page" : undefined}>{l}</Link>)}</nav>
      {tab === "today" && <Today />}
      {tab === "next" && <List title="Coming up" filter="upcoming=true&status=planned,paused" empty="Nothing scheduled ahead. Your days are open." dated />}
      {tab === "library" && <List title="Your library" filter="in_library=true&status=planned,paused" empty="Tap Add to save an idea here, and pick it whenever you like." />}
      {tab === "main" && <MainQuests />}
      {tab === "all" && <AllList />}
    </>
  );
}

function NewRedirect({ onOpen }: { onOpen: () => void }) {
  const nav = useNavigate();
  useEffect(() => { onOpen(); nav("/quests", { replace: true }); }, []);  // eslint-disable-line react-hooks/exhaustive-deps
  return null;
}

function List({ title, filter, empty, dated = false }: { title: string; filter: string; empty: string; dated?: boolean }) {
  const list = useQuests(filter);
  if (!list.data) return list.error ? <div className="banner warn" role="alert">{issues(list.error)}</div> : <div className="loading">Loading…</div>;
  const n = list.data.length;
  return <Win title={title} aside={n ? `${n} quest${n === 1 ? "" : "s"}` : undefined}>
    {n ? <div className="qlist">{list.data.map((q) => <QuestRow key={q.id} q={q} showDate={dated} />)}</div> : <div className="winbody"><p className="empty" style={{ margin: 0 }}>{empty}</p></div>}</Win>;
}

const ENERGY = [["low", "Low"], ["medium", "Okay"], ["high", "High"]] as const;

function Today() {
  const plan = usePlan();
  const status = useStatus();
  const refresh = useRefreshAll();
  const toast = useToast();
  const [energy, setEnergy] = useState<"low" | "medium" | "high" | null>(null);
  const [minutes, setMinutes] = useState("");
  const [busy, setBusy] = useState(false);
  if (!plan.data) return plan.error ? <div className="banner warn" role="alert">{issues(plan.error)}</div> : <div className="loading">Loading…</div>;
  const p = plan.data;
  const at = energy ?? (p.mode === "low_energy" ? "low" : "medium");
  const checkin = async (e: "low" | "medium" | "high", mode: "minimum" | "rest" | null = null) => {
    setBusy(true); setEnergy(e);
    try {
      await api("/checkin", { method: "POST", body: { energy: e, focus_minutes: minutes === "" ? null : Number(minutes), mode } });
      refresh();
      toast(mode === "rest" ? "Rest day. The day is yours." : mode === "minimum" ? "One small quest is plenty today." : e === "low" ? "Today’s quests are about half the size." : "Today’s plan fits how you feel.");
    } catch (x) { toast(issues(x), true); } finally { setBusy(false); }
  };
  const today = p.items.filter((i) => i.role !== "exploration"), sealed = p.items.filter((i) => i.role === "exploration");
  const sum = (xs: { minutes: number }[]) => xs.reduce((t, i) => t + i.minutes, 0);
  const done = p.items.filter((i) => i.quest.status === "done").reduce((t, i) => t + (i.quest.actual_minutes ?? i.minutes), 0);
  const left = sum(today.filter((i) => i.quest.status !== "done")), week = p.week.reduce((t, q) => t + q.estimated_minutes, 0);
  const all = Math.max(1, done + left + week), pct = (n: number) => `${(n / all) * 100}%`;
  return (
    <div className="stack">
      <BuiltForYou />
      <Win title="Today" aside={MODE_LABEL[p.mode] ?? p.mode}>
        <div className="winbody stack" style={{ gap: 12, paddingBottom: 6 }}>
          <div className="row"><span className="small dim">How’s your energy?</span><Seg label="Energy" value={at} onChange={(v) => { if (!busy) void checkin(v); }} options={ENERGY.map(([value, label]) => ({ value, label }))} /></div>
          <div><div className="budget" role="img" aria-label={`Done ${done} minutes, today ${left} minutes, this week ${week} minutes`}><i className="d" style={{ width: pct(done) }} /><i className="c" style={{ width: pct(left) }} /><i className="b" style={{ width: pct(week) }} /></div>
            <div className="legend"><span style={{ ["--c" as string]: "var(--good)" }}>Done {done}m</span><span>Today {left}m</span><span style={{ ["--c" as string]: "var(--accent2)" }}>This week {week}m</span></div></div>
        </div>
        {today.length > 0 && <><div className="groupl">Today</div><div className="qlist">{today.map((i) => <QuestRow key={i.id} q={i.quest} minutes={i.minutes} start={i.timed && i.quest.status !== "done" ? fmtTime(i.start_at) : undefined} note={i.protected_block && i.quest.status !== "done" ? `in ${i.protected_block}` : undefined} />)}</div></>}
        {p.week.length > 0 && <><div className="groupl">Any time this week</div><div className="qlist">{p.week.map((q) => <QuestRow key={q.id} q={q} />)}</div></>}
        {sealed.length > 0 && <><div className="groupl">Exploration</div><div className="qlist">{sealed.map((i) => <QuestRow key={i.id} q={i.quest} minutes={i.minutes} sealed={!p.daily_clear} reveal={p.daily_clear} />)}</div></>}
        {!today.length && !p.week.length && <div className="winbody"><p className="empty" style={{ margin: 0 }}>{p.mode === "rest" ? "Nothing planned. The day is yours." : "Nothing planned right now. Tap Add when something comes to mind."}</p></div>}
        <details className="personal quiet" style={{ margin: "8px 16px 0" }}><summary>Change today</summary>
          <div className="row"><label htmlFor="mins" className="small dim">Minutes you have</label><input id="mins" type="number" min={0} max={600} value={minutes} style={{ width: 96 }} onChange={(e) => setMinutes(e.target.value)} />
            <button type="button" className="btn sm" disabled={busy || minutes === ""} onClick={() => checkin(at)}>Fit today to this</button></div>
          <div className="row"><button type="button" className="btn sm" disabled={busy} onClick={() => checkin("low", "minimum")}>One small quest only</button><button type="button" className="btn sm" disabled={busy} onClick={() => checkin("low", "rest")}>Rest day</button></div></details>
        <div className="qfoot small"><Link to="/quests/all">All quests, past and present</Link><Link to="/practice">Five-question challenge</Link></div>
      </Win>
      {status.data?.tomorrow_ready && <TomorrowCard />}
      <DailyPracticeCard />
    </div>
  );
}

function AllList() {
  const [status, setStatus] = useState("done");
  const [attribute, setAttribute] = useState("");
  const list = useQuests(new URLSearchParams({ status, ...(attribute ? { attribute } : {}) }).toString());
  return (
    <Win title="All quests" aside={<Link to="/quests">Back to today</Link>}>
      <div className="winbody row">
        <Seg label="Which quests" value={status} onChange={setStatus} options={[{ value: "done", label: "Done" }, { value: "planned,in_progress,paused", label: "Open" }, { value: "skipped,expired,cancelled", label: "Set aside" }]} />
        <select aria-label="Lane" value={attribute} onChange={(e) => setAttribute(e.target.value)} style={{ width: "auto" }}><option value="">All lanes</option>{ATTR_ORDER.map((k) => <option key={k} value={k}>{ATTR[k].name}</option>)}</select>
      </div>
      {list.isLoading && <div className="loading">Loading…</div>}
      {list.data && (list.data.length ? <div className="qlist">{list.data.map((q) => <QuestRow key={q.id} q={q} showDate />)}</div> : <div className="winbody"><p className="empty" style={{ margin: 0 }}>Nothing here yet.</p></div>)}
    </Win>
  );
}

/* ---------------------------------------------------------------- main quests (goals) */

function MainQuests() {
  const goals = useGoals();
  const status = useStatus();
  const flow = useQuestFlow();
  const nav = useNavigate();
  const [creating, setCreating] = useState(false);
  if (!goals.data) return goals.error ? <div className="banner warn" role="alert">{issues(goals.error)}</div> : <div className="loading">Loading…</div>;
  if (creating) return <div style={{ maxWidth: 640 }}><GoalForm onCancel={() => setCreating(false)} onDone={(g) => { if (g.new_title) flow.title(g.new_title, `/path/${g.id}`); else nav(`/path/${g.id}`); }} /></div>;
  const path = status.data?.path, others = goals.data.filter((g) => !["archived", "abandoned"].includes(g.status) && g.id !== path?.goal_id);
  return (
    <div className="stack" style={{ maxWidth: 640 }}>
      {path && <PathCard p={path} />}
      {!path && !others.length && <Win title="Main quests"><div className="winbody"><p style={{ margin: 0 }}>No goal yet, and that’s fine. When one comes to mind, Ascend maps the way to it.</p></div></Win>}
      {others.length > 0 && path && <div className="small dim">Other main quests</div>}
      {others.map((g) => (
        <Link key={g.id} to={`/path/${g.id}`} className="win mq" style={{ ...acStyle(g.attribute), textDecoration: "none" }}><div className="winbody tight">
          <div className="row tiny dim"><Glyph k={g.attribute} size={14} />{ATTR[g.attribute].name}{g.status !== "active" && <span className="tag">{({ draft: "Idea", dormant: "Parked", completed: "Complete" } as Record<string, string>)[g.status]}</span>}</div>
          <b>{g.title}</b>
          {g.progress.total > 0 && <><div className="prog">{g.milestones.map((m) => <i key={m.id} className={m.done_at ? "on" : ""} />)}</div><div className="tiny dim">{g.progress.done} of {g.progress.total} milestones</div></>}
        </div></Link>))}
      <div><button type="button" className="btn" onClick={() => setCreating(true)}>New main quest</button></div>
    </div>
  );
}
