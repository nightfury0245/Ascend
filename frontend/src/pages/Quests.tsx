import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Link, Navigate, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { ApiError, api, issues } from "../api/client";
import { useCatalogue, useGoals, usePlan, useQuests, useRefreshAll } from "../api/hooks";
import type { AttrKey, Goal } from "../api/types";
import { ATTR_ORDER } from "../api/types";
import { QuestRow } from "../components/QuestRow";
import { useQuestFlow } from "../flows/QuestFlow";
import { ATTR, Glyph, Seg, Win, acStyle, cap, fmtDate, fmtTime, useToast } from "../components/ui";
import { MODE_LABEL } from "./Status";
import { BuiltForYou } from "./QuestBuilder";

const TABS = [["today", "Today"], ["all", "All quests"], ["main", "Main quests"]] as const;

export default function QuestsPage() {
  const { tab = "today" } = useParams();
  const flow = useQuestFlow();
  if (tab === "new") { return <NewRedirect onOpen={() => flow.create({ scheduled_date: null })} />; }
  if (!TABS.some(([t]) => t === tab)) return <Navigate to="/quests" replace />;
  return (
    <>
      <div className="topbar"><h1 className="h1">Quests</h1><span className="spacer" />
        <Link className="btn" to="/practice">Quick challenge</Link>
        <button type="button" className="btn ghost" onClick={() => flow.create({ scheduled_date: null })}>Write my own</button>
        <Link className="btn primary" to="/build">New quest</Link></div>
      <BuiltForYou />
      <nav className="tabs" aria-label="Quest views">{TABS.map(([t, l]) => <Link key={t} to={t === "today" ? "/quests" : `/quests/${t}`} className={tab === t ? "active" : ""} aria-current={tab === t ? "page" : undefined}>{l}</Link>)}</nav>
      {tab === "today" && <TodayList />}
      {tab === "all" && <AllList />}
      {tab === "main" && <MainQuests />}
    </>
  );
}

function NewRedirect({ onOpen }: { onOpen: () => void }) {
  const nav = useNavigate();
  useEffect(() => { onOpen(); nav("/quests/all", { replace: true }); }, []);  // eslint-disable-line react-hooks/exhaustive-deps
  return null;
}

function TodayList() {
  const plan = usePlan();
  if (plan.isLoading) return <div className="loading">Loading…</div>;
  if (!plan.data) return <div className="banner warn" role="alert">{issues(plan.error)}</div>;
  const p = plan.data;
  return (
    <Win title={`Today · ${MODE_LABEL[p.mode] ?? p.mode}`} aside={`${p.focus_minutes_planned} of ${p.budget_minutes} min planned`}>
      {p.items.length ? <div className="qlist">{p.items.map((i) => <QuestRow key={i.id} q={i.quest} start={fmtTime(i.start_at)} sealed={i.role === "exploration" && !p.daily_clear}
        note={i.role === "core" ? "Core" : i.role === "optional" ? "Optional" : i.role === "minimum_option" ? "Minimum option" : undefined} />)}</div>
        : <div className="winbody"><p className="empty" style={{ margin: 0 }}>Nothing planned today.</p></div>}
    </Win>
  );
}

function AllList() {
  const [status, setStatus] = useState("planned,in_progress,paused");
  const [attribute, setAttribute] = useState("");
  const [kind, setKind] = useState("");
  const qs = new URLSearchParams({ status, ...(attribute ? { attribute } : {}), ...(kind ? { kind } : {}) }).toString();
  const list = useQuests(qs);
  return (
    <Win title="All quests" aside={list.data ? `${list.data.length} shown` : undefined}>
      <div className="winbody row">
        <Seg label="Status" value={status} onChange={setStatus} options={[{ value: "planned,in_progress,paused", label: "Open" }, { value: "done", label: "Done" }, { value: "skipped,expired", label: "Skipped" }, { value: "cancelled", label: "Cancelled" }]} />
        <select aria-label="Attribute" value={attribute} onChange={(e) => setAttribute(e.target.value)} style={{ width: "auto" }}>
          <option value="">All attributes</option>{ATTR_ORDER.map((k) => <option key={k} value={k}>{ATTR[k].name}</option>)}</select>
        <select aria-label="Type" value={kind} onChange={(e) => setKind(e.target.value)} style={{ width: "auto" }}>
          <option value="">All types</option>{["main", "daily", "side", "challenge", "exploration"].map((k) => <option key={k} value={k}>{cap(k)}</option>)}</select>
      </div>
      {list.isLoading && <div className="loading">Loading…</div>}
      {list.data && (list.data.length ? <div className="qlist">{list.data.map((q) => <QuestRow key={q.id} q={q} showDate note={!q.scheduled_date && q.status === "planned" ? "In pool" : undefined} />)}</div>
        : <div className="winbody"><p className="empty" style={{ margin: 0 }}>No quests match.</p></div>)}
    </Win>
  );
}

/* ---------------------------------------------------------------- main quests (goals) */

function MainQuests() {
  const goals = useGoals();
  const [params, setParams] = useSearchParams();
  const [creating, setCreating] = useState(false);
  const sel = params.get("goal");
  if (goals.isLoading) return <div className="loading">Loading…</div>;
  if (!goals.data) return <div className="banner warn" role="alert">{issues(goals.error)}</div>;
  const visible = goals.data.filter((g) => g.status !== "archived");
  const selected = goals.data.find((g) => g.id === sel) ?? null;
  return (
    <div className="grid-list">
      <div className="stack" style={{ gap: 10 }}>
        <button type="button" className="btn" onClick={() => { setCreating(true); setParams({}, { replace: true }); }}>New main quest</button>
        {visible.length === 0 && <p className="empty">No main quests yet. A main quest is a meaningful life goal: it belongs to one attribute and builds one skill.</p>}
        {ATTR_ORDER.filter((k) => visible.some((g) => g.attribute === k)).map((k) => (
          <div key={k} className="stack" style={{ gap: 8 }}>
            <div className="row tiny dim" style={acStyle(k)}><Glyph k={k} size={14} />{ATTR[k].name}</div>
            {visible.filter((g) => g.attribute === k).map((g) => (
              <button key={g.id} type="button" className={`win mq ${sel === g.id ? "sel" : ""}`} style={acStyle(g.attribute)} aria-pressed={sel === g.id}
                onClick={() => { setCreating(false); setParams({ goal: g.id }, { replace: true }); }}>
                <div className="winbody tight">
                  <div className="row" style={{ justifyContent: "space-between" }}><b>{g.title}</b>{g.status !== "active" && <span className="tag">{cap(g.status)}</span>}</div>
                  <div className="prog">{g.milestones.map((m) => <i key={m.id} className={m.done_at ? "on" : ""} />)}</div>
                  <div className="tiny dim">{g.progress.done}/{g.progress.total} milestones · {g.open_quests} open quests</div>
                </div>
              </button>))}
          </div>))}
      </div>
      {creating ? <GoalForm onDone={(id) => { setCreating(false); setParams(id ? { goal: id } : {}, { replace: true }); }} />
        : selected ? <GoalDetail g={selected} /> : <Win title="Main quest"><div className="winbody"><p className="empty" style={{ margin: 0 }}>Choose a main quest, or create one.</p></div></Win>}
    </div>
  );
}

const NEXT_STATUS: Record<string, [string, string][]> = {
  active: [["completed", "Mark complete"], ["dormant", "Pause (dormant)"], ["abandoned", "Abandon"]],
  draft: [["active", "Activate"], ["abandoned", "Abandon"]],
  dormant: [["active", "Reactivate"], ["abandoned", "Abandon"]],
  completed: [["archived", "Archive"]], abandoned: [["archived", "Archive"], ["active", "Reactivate"]],
};

interface Recap { cleared: number; partial: number; not_cleared: number; minutes: number; blockers: { key: string; count: number }[]; next_quest: string | null; next_milestone: string | null }

function GoalRecap({ id }: { id: string }) {
  const r = useQuery({ queryKey: ["goal-recap", id], queryFn: () => api<Recap>(`/goals/${id}/recap`) }).data;
  const next = r?.next_quest ?? r?.next_milestone;
  if (!r || !(r.cleared + r.partial + r.not_cleared || next)) return null;
  return <div className="field"><span className="label">So far</span>
    <ul className="notes">
      {r.cleared + r.partial + r.not_cleared > 0 && <li>{r.cleared} cleared{r.partial > 0 && `, ${r.partial} partly`}{r.not_cleared > 0 && `, ${r.not_cleared} not cleared`} · {r.minutes} min logged</li>}
      {r.blockers.length > 0 && <li>In the way: {r.blockers.map((b) => `${b.key.replace(/_/g, " ")} (${b.count})`).join(", ")}</li>}
      {next && <li>Next: {next}</li>}
    </ul></div>;
}

function GoalDetail({ g }: { g: Goal }) {
  const refresh = useRefreshAll();
  const toast = useToast();
  const flow = useQuestFlow();
  const quests = useQuests(`goal_id=${g.id}&status=planned,in_progress,paused,done`);
  const [editing, setEditing] = useState(false);
  const [ms, setMs] = useState("");
  const call = async (fn: () => Promise<unknown>, msg: string) => {
    try { await fn(); refresh(); toast(msg); }
    catch (e) { toast(e instanceof ApiError && e.code === "version_conflict" ? "This goal changed elsewhere; it has been reloaded." : issues(e), true); refresh(); }
  };
  if (editing) return <GoalForm goal={g} onDone={() => setEditing(false)} />;
  return (
    <Win title="Main quest" attr={g.attribute} aside={cap(g.status)}>
      <div className="winbody stack">
        <div>
          <h2 className="h2">{g.title}</h2>
          <div className="meta"><span>{ATTR[g.attribute].name}</span><span>{cap(g.priority)} priority</span>{g.target_date && <span>Due {fmtDate(g.target_date)}</span>}
            {g.serves_value && <span>Serves {g.serves_value}</span>}{g.last_progress && <span>Last progress {fmtDate(g.last_progress)}</span>}</div>
        </div>
        <GoalRecap id={g.id} />
        {g.why && <p className="small" style={{ margin: 0 }}><span className="dim">Why: </span>{g.why}</p>}
        {g.description && <p className="small dim" style={{ margin: 0, whiteSpace: "pre-wrap" }}>{g.description}</p>}
        <div className="field"><span className="label">Milestones (+100 XP each)</span>
          <div className="chapters">
            {g.milestones.map((m, i) => (
              <div key={m.id} className={`ch ${m.done_at ? "done" : ""}`}>
                <button type="button" className="mk" aria-label={`${m.done_at ? "Reopen" : "Complete"} milestone ${m.title}`} aria-pressed={!!m.done_at}
                  onClick={() => call(() => api(`/milestones/${m.id}`, { method: "PATCH", body: { done: !m.done_at } }), m.done_at ? "Milestone reopened." : "Milestone reached.")}>{m.done_at ? "✓" : i + 1}</button>
                <div><div className="small">{m.title}</div>{m.done_at && <div className="tiny dim">Reached {fmtDate(m.done_at)}</div>}</div>
                {!m.done_at && g.status === "active" && <button type="button" className="btn ghost sm" onClick={() => flow.create({ attribute: g.attribute, goal_id: g.id, milestone_id: m.id, kind: "main", scheduled_date: null })}>Add quest</button>}
              </div>))}
          </div>
          <div className="row" style={{ flexWrap: "nowrap" }}>
            <input type="text" aria-label="New milestone" placeholder="Add a milestone" value={ms} maxLength={160} onChange={(e) => setMs(e.target.value)} />
            <button type="button" className="btn sm" disabled={!ms.trim()} onClick={() => call(async () => { await api(`/goals/${g.id}/milestones`, { method: "POST", body: { title: ms.trim() } }); setMs(""); }, "Milestone added.")}>Add</button>
          </div>
        </div>
        <div className="field"><span className="label">Quests</span>
          {quests.data && quests.data.length ? <div className="qlist" style={{ margin: "0 -16px" }}>{quests.data.map((q) => <QuestRow key={q.id} q={q} showDate />)}</div>
            : <p className="empty" style={{ margin: 0 }}>No quests yet.</p>}
          {g.status === "active" && <div><button type="button" className="btn sm" onClick={() => flow.create({ attribute: g.attribute, goal_id: g.id, kind: "main", scheduled_date: null })}>Add a quest</button></div>}
        </div>
        <div className="row">
          {(NEXT_STATUS[g.status] ?? []).map(([s, l]) => (
            <button key={s} type="button" className={`btn sm ${s === "abandoned" ? "ghost" : ""}`}
              onClick={() => call(() => api(`/goals/${g.id}/status`, { method: "POST", body: { status: s }, ifMatch: g.version }), s === "completed" ? "Main quest complete. +300 XP" : `Now ${s}.`)}>{l}</button>))}
          <span className="spacer" />
          <button type="button" className="btn ghost sm" onClick={() => setEditing(true)}>Edit</button>
        </div>
      </div>
    </Win>
  );
}

function GoalForm({ goal, onDone }: { goal?: Goal; onDone: (id?: string) => void }) {
  const cat = useCatalogue();
  const refresh = useRefreshAll();
  const toast = useToast();
  const [f, setF] = useState({ title: goal?.title ?? "", attribute: (goal?.attribute ?? "career") as AttrKey, skill_key: "", why: goal?.why ?? "", description: goal?.description ?? "",
    priority: goal?.priority ?? "medium", target_date: goal?.target_date ?? "", serves_value: goal?.serves_value ?? "", milestones: "", specialisations: "" });
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = <K extends keyof typeof f>(k: K, v: (typeof f)[K]) => setF((x) => ({ ...x, [k]: v }));
  const skills = cat.data?.attributes.find((a) => a.key === f.attribute)?.skills.filter((s) => !s.pattern_only && !s.private) ?? [];
  const suggest = async () => {
    try {
      const r = await api<{ proposal: { attribute: AttrKey; skill_key: string; milestones: string[]; why?: string } }>("/ai/goal-proposal", { method: "POST", body: { text: f.title, attribute_hint: f.attribute } });
      setF((x) => ({ ...x, attribute: r.proposal.attribute, skill_key: r.proposal.skill_key, milestones: x.milestones || r.proposal.milestones.join("\n") }));
    } catch (e) { setErr(issues(e)); }
  };
  const save = async () => {
    setBusy(true); setErr(null);
    try {
      if (goal) {
        await api(`/goals/${goal.id}`, { method: "PATCH", ifMatch: goal.version, body: { title: f.title.trim(), why: f.why.trim() || null, description: f.description.trim() || null,
          priority: f.priority, serves_value: f.serves_value || null, ...(f.target_date ? { target_date: f.target_date } : { clear_target_date: true }) } });
        toast("Main quest updated."); refresh(); onDone(goal.id);
      } else {
        const g = await api<Goal>("/goals", { method: "POST", body: { title: f.title.trim(), attribute: f.attribute, skill_key: f.skill_key || null, why: f.why.trim() || null,
          description: f.description.trim() || null, priority: f.priority, target_date: f.target_date || null, serves_value: f.serves_value || null,
          milestones: f.milestones.split("\n").map((s) => s.trim()).filter(Boolean), specialisations: f.specialisations.split(",").map((s) => s.trim()).filter(Boolean) } });
        toast("Main quest accepted."); refresh(); onDone(g.id);
      }
    } catch (e) { setErr(e instanceof ApiError && e.code === "version_conflict" ? "This goal changed elsewhere. Cancel and reopen it." : issues(e)); setBusy(false); }
  };
  return (
    <Win title={goal ? "Edit main quest" : "New main quest"} attr={f.attribute}>
      <div className="winbody stack">
        <div className="field"><label htmlFor="gt">Goal</label>
          <div className="row" style={{ flexWrap: "nowrap" }}><input id="gt" type="text" value={f.title} maxLength={160} onChange={(e) => set("title", e.target.value)} placeholder="e.g. Land a senior engineering role" />
            {!goal && <button type="button" className="btn sm" disabled={f.title.trim().length < 5} onClick={suggest}>Suggest structure</button>}</div></div>
        {!goal && <div className="grid2">
          <div className="field"><label htmlFor="gat">Attribute</label><select id="gat" value={f.attribute} onChange={(e) => setF((x) => ({ ...x, attribute: e.target.value as AttrKey, skill_key: "" }))}>
            {ATTR_ORDER.map((k) => <option key={k} value={k}>{ATTR[k].name}</option>)}</select></div>
          <div className="field"><label htmlFor="gsk">Skill it builds</label><select id="gsk" value={f.skill_key} onChange={(e) => set("skill_key", e.target.value)}>
            <option value="">Choose…</option>{skills.map((s) => <option key={s.key} value={s.key}>{s.name}</option>)}</select></div>
        </div>}
        <div className="field"><label htmlFor="gw">Why it matters (optional)</label><input id="gw" type="text" value={f.why} maxLength={1000} onChange={(e) => set("why", e.target.value)} /></div>
        <div className="grid3">
          <div className="field"><label htmlFor="gpr">Priority</label><select id="gpr" value={f.priority} onChange={(e) => set("priority", e.target.value)}>
            {["low", "medium", "high", "critical"].map((p) => <option key={p} value={p}>{cap(p)}</option>)}</select></div>
          <div className="field"><label htmlFor="gtd">Target date</label><input id="gtd" type="date" value={f.target_date} onChange={(e) => set("target_date", e.target.value)} /></div>
          <div className="field"><label htmlFor="gsv">Serves value</label><input id="gsv" type="text" value={f.serves_value} maxLength={40} onChange={(e) => set("serves_value", e.target.value)} /></div>
        </div>
        {!goal && <>
          <div className="field"><label htmlFor="gms">Milestones, one per line</label><textarea id="gms" value={f.milestones} onChange={(e) => set("milestones", e.target.value)} /></div>
          <div className="field"><label htmlFor="gsp">Specialisations, comma-separated (optional)</label><input id="gsp" type="text" value={f.specialisations} onChange={(e) => set("specialisations", e.target.value)} /></div>
        </>}
        <div className="field"><label htmlFor="gde">Notes (optional)</label><textarea id="gde" value={f.description} maxLength={4000} style={{ minHeight: 60 }} onChange={(e) => set("description", e.target.value)} /></div>
        {err && <p className="err" role="alert">{err}</p>}
        <div className="row"><button type="button" className="btn primary" disabled={busy || !f.title.trim()} onClick={save}>{goal ? "Save" : "Accept main quest"}</button>
          <button type="button" className="btn ghost" onClick={() => onDone(goal?.id)}>Cancel</button></div>
      </div>
    </Win>
  );
}
