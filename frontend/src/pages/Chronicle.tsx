import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Link, Navigate, useParams } from "react-router-dom";
import { api, issues } from "../api/client";
import { keys, useAchievements, useInsights, useLog, useRefreshAll } from "../api/hooks";
import type { AttrKey } from "../api/types";
import { ATTR_ORDER } from "../api/types";
import { useQuestFlow } from "../flows/QuestFlow";
import { ATTR, Bar, Glyph, LineChart, Seg, Win, acStyle, cap, fmtDate, todayLocal, useToast } from "../components/ui";
import { LogList } from "./Attributes";

const TABS = [["reflection", "Today's reflection"], ["week", "Week"], ["history", "History"], ["log", "System log"], ["insights", "Insights"], ["achievements", "Achievements"]] as const;

interface Reflection {
  date: string; headline: string; xp: number; evidence_count: number; attributes_touched: AttrKey[];
  completed: { title: string; attribute: AttrKey; outcome: string; xp: number; learning: string | null }[];
  challenges: string[]; learnings: string[]; recommendations: string[];
  notes: { wins: string | null; challenges: string | null; insight: string | null } | null;
}
interface History { attributes: Record<string, { date: string; development: number; xp: number; level: number }[]>; days: { date: string; core_planned: number; core_cleared: number; quests_recorded: number; xp: number }[] }

export default function ChroniclePage() {
  const { tab = "reflection" } = useParams();
  if (!TABS.some(([t]) => t === tab)) return <Navigate to="/chronicle" replace />;
  return (
    <>
      <div className="topbar"><h1 className="h1">Chronicle</h1></div>
      <nav className="tabs" aria-label="Chronicle views">{TABS.map(([t, l]) => <Link key={t} to={t === "reflection" ? "/chronicle" : `/chronicle/${t}`} className={tab === t ? "active" : ""} aria-current={tab === t ? "page" : undefined}>{l}</Link>)}</nav>
      {tab === "reflection" && <ReflectionView />}
      {tab === "week" && <WeekView />}
      {tab === "history" && <HistoryView />}
      {tab === "log" && <LogView />}
      {tab === "insights" && <InsightsView />}
      {tab === "achievements" && <AchievementsView />}
    </>
  );
}

function shift(iso: string, n: number) { const d = new Date(iso + "T12:00:00"); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10); }

function ReflectionView() {
  const today = todayLocal();
  const [day, setDay] = useState(today);
  const r = useQuery({ queryKey: keys.reflection(day), queryFn: () => api<Reflection>(`/reflections/${day}`) });
  const toast = useToast();
  const refresh = useRefreshAll();
  const [notes, setNotes] = useState({ wins: "", challenges: "", insight: "" });
  useEffect(() => { const n = r.data?.notes; setNotes({ wins: n?.wins ?? "", challenges: n?.challenges ?? "", insight: n?.insight ?? "" }); }, [r.data]);
  const save = async () => {
    try { await api(`/reflections/${day}`, { method: "PUT", body: { wins: notes.wins || null, challenges: notes.challenges || null, insight: notes.insight || null } }); toast("Reflection saved."); refresh(); }
    catch (e) { toast(issues(e), true); }
  };
  return (
    <div className="grid-side">
      <Win title={day === today ? "Today" : fmtDate(day)} aside={
        <span className="row" style={{ gap: 4 }}><button type="button" className="btn ghost sm" onClick={() => setDay(shift(day, -1))} aria-label="Previous day">‹</button>
          <button type="button" className="btn ghost sm" disabled={day >= today} onClick={() => setDay(shift(day, 1))} aria-label="Next day">›</button></span>}>
        <div className="winbody stack">
          {r.isLoading && <div className="loading">Loading…</div>}
          {r.data && <>
            <div><div className="h2">{r.data.headline}</div>
              <div className="meta"><span>+{r.data.xp} XP</span><span>{r.data.completed.length} quests recorded</span><span>{r.data.evidence_count} evidence</span></div></div>
            {r.data.attributes_touched.length > 0 && <div className="row">{r.data.attributes_touched.map((a) => <span key={a} className="tag" style={{ ...acStyle(a), color: ATTR[a].color }}><Glyph k={a} size={12} />{ATTR[a].name}</span>)}</div>}
            {r.data.completed.length > 0 && <div>{r.data.completed.map((c, i) => (
              <div key={i} className="xpline" style={acStyle(c.attribute)}><span>{c.title} <span className="faint">· {c.outcome.replace("_", " ")}</span></span><b>+{c.xp}</b></div>))}</div>}
            {r.data.learnings.length > 0 && <div><div className="tiny dim">What you learned</div><ul className="notes">{r.data.learnings.map((l, i) => <li key={i}>{l}</li>)}</ul></div>}
            {r.data.challenges.length > 0 && <div><div className="tiny dim">What got in the way</div><ul className="notes">{r.data.challenges.map((l, i) => <li key={i}>{l}</li>)}</ul></div>}
            {r.data.recommendations.length > 0 && <div className="banner"><div className="tiny dim">For tomorrow</div><ul className="notes">{r.data.recommendations.map((l, i) => <li key={i}>{l}</li>)}</ul></div>}
          </>}
          {r.error && <p className="err" role="alert">{issues(r.error)}</p>}
        </div>
      </Win>
      <Win title="Your notes">
        <div className="winbody stack">
          {([["wins", "What went well?"], ["challenges", "What was hard?"], ["insight", "One thing to carry forward"]] as const).map(([k, l]) => (
            <div className="field" key={k}><label htmlFor={`rf-${k}`}>{l}</label>
              <textarea id={`rf-${k}`} value={notes[k]} maxLength={2000} style={{ minHeight: 64 }} onChange={(e) => setNotes({ ...notes, [k]: e.target.value })} /></div>))}
          <div><button type="button" className="btn primary" onClick={save}>Save reflection</button></div>
          <p className="tiny faint" style={{ margin: 0 }}>Notes are private and never shown on other devices' summary views.</p>
        </div>
      </Win>
    </div>
  );
}

interface Week {
  start: string; end: string; cleared: number; partial: number; not_cleared: number; minutes: number; days_shown_up: number;
  lanes: { attribute: AttrKey; minutes: number; previous: number }[]; blockers: { key: string; count: number }[];
  moved: string[]; milestones: string[]; carry_forward: string[];
}

function WeekView() {
  const today = todayLocal();
  const [day, setDay] = useState(today);
  const r = useQuery({ queryKey: ["week", day], queryFn: () => api<Week>(`/reviews/week/${day}`) });
  const w = r.data;
  if (!w) return r.error ? <div className="banner warn" role="alert">{issues(r.error)}</div> : <div className="loading">Loading…</div>;
  const max = Math.max(1, ...w.lanes.map((l) => l.minutes));
  const list = (title: string, items: string[]) => items.length > 0 && <div><div className="tiny dim">{title}</div><ul className="notes">{items.map((x, i) => <li key={i}>{x}</li>)}</ul></div>;
  return (
    <div className="grid-side">
      <Win title={`${fmtDate(w.start)} – ${fmtDate(w.end)}`} aside={
        <span className="row" style={{ gap: 4 }}><button type="button" className="btn ghost sm" onClick={() => setDay(shift(w.start, -7))} aria-label="Previous week">‹</button>
          <button type="button" className="btn ghost sm" disabled={w.end >= today} onClick={() => setDay(shift(w.start, 7))} aria-label="Next week">›</button></span>}>
        <div className="winbody stack">
          <div className="h2">{w.cleared} quest{w.cleared === 1 ? "" : "s"} cleared</div>
          <div className="meta"><span>Showed up {w.days_shown_up} day{w.days_shown_up === 1 ? "" : "s"}</span>{w.partial > 0 && <span>{w.partial} partly done</span>}{w.not_cleared > 0 && <span>{w.not_cleared} not cleared</span>}</div>
          {list("What moved", [...w.milestones.map((x) => `Milestone: ${x}`), ...w.moved])}
          {list("What got in the way", w.blockers.map((b) => `${cap(b.key.replace(/_/g, " "))} (${b.count})`))}
          {list("What you wanted to carry forward", w.carry_forward)}
        </div>
      </Win>
      <Win title="Where your time went" aside={`${w.minutes} min`}>
        <div className="winbody stack">
          {w.lanes.map((l) => <div key={l.attribute} style={acStyle(l.attribute)}>
            <div className="xpline"><span>{ATTR[l.attribute].name}</span><span><b>{l.minutes} min</b> <span className="faint">· {l.previous} the week before</span></span></div>
            <Bar fraction={l.minutes / max} attr={l.attribute} /></div>)}
          <p className="tiny faint" style={{ margin: 0 }}>Minutes you logged when finishing quests, not time in the app.</p>
        </div>
      </Win>
    </div>
  );
}

function HistoryView() {
  const [range, setRange] = useState(28);
  const to = todayLocal();
  const h = useQuery({ queryKey: [...keys.history, range], queryFn: () => api<History>(`/progress/history?from=${shift(to, -range)}&to=${to}`) });
  const [hidden, setHidden] = useState<AttrKey[]>([]);
  if (!h.data) return h.isLoading ? <div className="loading">Loading…</div> : <div className="banner warn">{issues(h.error)}</div>;
  const series = ATTR_ORDER.filter((k) => !hidden.includes(k)).map((k) => ({ name: ATTR[k].name, color: ATTR[k].color, points: (h.data.attributes[k] ?? []).map((p) => ({ x: p.date, y: p.development })) }));
  const days = h.data.days;
  const cleared = days.filter((d) => d.core_planned > 0 && d.core_cleared >= d.core_planned).length;
  const maxXp = Math.max(50, ...days.map((d) => d.xp));
  return (
    <div className="stack">
      <Win title="Development" aside={<Seg label="Range" value={range} onChange={setRange} options={[{ value: 7, label: "7d" }, { value: 28, label: "28d" }, { value: 84, label: "12w" }, { value: 365, label: "1y" }]} />}>
        <div className="winbody stack">
          <div className="row">{ATTR_ORDER.map((k) => <button key={k} type="button" className="chip" style={acStyle(k)} aria-pressed={!hidden.includes(k)}
            onClick={() => setHidden((x) => x.includes(k) ? x.filter((y) => y !== k) : [...x, k])}><Glyph k={k} size={12} />{ATTR[k].name}</button>)}</div>
          <LineChart series={series} height={200} label={`Development by attribute, last ${range} days`} />
        </div>
      </Win>
      <Win title="Days" aside={`${cleared} of ${days.length} days with all core quests cleared`}>
        <div className="winbody">
          {days.length === 0 ? <p className="empty" style={{ margin: 0 }}>Day summaries appear once a day has closed.</p> : (
            <LineChart label="XP per day" max={maxXp} series={[{ name: "XP", color: "var(--accent)", points: days.map((d) => ({ x: d.date, y: d.xp })) }]} />)}
          {days.length > 0 && <div style={{ marginTop: 10 }}>{days.slice(-7).reverse().map((d) => (
            <div key={d.date} className="xpline"><span>{fmtDate(d.date)} · {d.core_cleared}/{d.core_planned} core · {d.quests_recorded} recorded</span><b>+{d.xp}</b></div>))}</div>}
        </div>
      </Win>
    </div>
  );
}

function LogView() {
  const log = useLog();
  const [attr, setAttr] = useState<string>("");
  const items = (log.data ?? []).filter((l) => !attr || l.attribute === attr);
  return (
    <Win title="System log" aside={<select aria-label="Filter by attribute" value={attr} onChange={(e) => setAttr(e.target.value)} style={{ width: "auto", padding: "4px 8px" }}>
      <option value="">All</option>{ATTR_ORDER.map((k) => <option key={k} value={k}>{ATTR[k].name}</option>)}</select>}>
      <div className="winbody tight">{log.isLoading ? <div className="loading">Loading…</div> : <LogList items={items} />}</div>
    </Win>
  );
}

function InsightsView() {
  const ins = useInsights();
  const refresh = useRefreshAll();
  const toast = useToast();
  const flow = useQuestFlow();
  if (!ins.data) return <div className="loading">{ins.error ? issues(ins.error) : "Loading…"}</div>;
  const dismiss = async (key: string) => { try { await api(`/insights/${encodeURIComponent(key)}/dismiss`, { method: "POST" }); refresh(); } catch (e) { toast(issues(e), true); } };
  return (
    <div className="stack" style={{ gap: 10 }}>
      {ins.data.length === 0 && <p className="empty">No patterns worth mentioning yet. Insights appear after a few days of play.</p>}
      {ins.data.map((i) => (
        <div key={i.key} className={`banner ${i.tone === "positive" ? "good" : i.tone === "warning" ? "warn" : ""}`} style={acStyle(i.attribute)}>
          <div className="row" style={{ justifyContent: "space-between" }}><b>{i.title}</b><span className="tag">{cap(i.tone)}</span></div>
          <div className="small dim" style={{ marginTop: 4 }}>{i.explanation}</div>
          {i.recommendation && <div className="small" style={{ marginTop: 4 }}>{i.recommendation}</div>}
          <div className="row" style={{ marginTop: 8 }}>
            {i.attribute && i.tone !== "positive" && <button type="button" className="btn sm" onClick={() => flow.create({ attribute: i.attribute! })}>Add a quest</button>}
            {i.attribute && <Link className="btn ghost sm" to={`/attributes/${i.attribute}`}>Open {ATTR[i.attribute].name}</Link>}
            <button type="button" className="btn ghost sm" onClick={() => dismiss(i.key)}>Dismiss</button>
          </div>
        </div>))}
      <p className="tiny faint">Insights are computed from your own data with fixed rules. Dismissed insights come back only if the pattern changes.</p>
    </div>
  );
}

function AchievementsView() {
  const a = useAchievements();
  if (!a.data) return <div className="loading">{a.error ? issues(a.error) : "Loading…"}</div>;
  const got = a.data.filter((x) => x.unlocked_at);
  return (
    <Win title="Achievements" aside={`${got.length} of ${a.data.length}`}>
      <div className="winbody acards" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))" }}>
        {a.data.map((x) => (
          <div key={x.code} className="banner" style={{ opacity: x.unlocked_at ? 1 : 0.5, ...acStyle(x.attribute as AttrKey | null) }}>
            <b>{x.title}</b><div className="tiny dim">{x.description}</div>
            <div className="tiny faint" style={{ marginTop: 4 }}>{x.unlocked_at ? `Unlocked ${fmtDate(x.unlocked_at)}` : "Locked"}</div>
          </div>))}
      </div>
    </Win>
  );
}
