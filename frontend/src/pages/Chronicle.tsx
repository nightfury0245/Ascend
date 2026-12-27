import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Link, Navigate, useParams } from "react-router-dom";
import { api, issues } from "../api/client";
import { keys, useAchievements, useInsights, useLog, useRefreshAll, useStatus } from "../api/hooks";
import type { AttrKey } from "../api/types";
import { ATTR_ORDER } from "../api/types";
import { ATTR, Bar, Emblem, Glyph, LineChart, Seg, Win, acStyle, fmtDate, todayLocal, useToast } from "../components/ui";
import { LogList } from "./Lanes";

const TABS = [["week", "Week"], ["history", "History"], ["log", "System log"], ["titles", "Titles"]] as const;

interface Reflection {
  date: string; headline: string; xp: number; evidence_count: number; attributes_touched: AttrKey[];
  completed: { title: string; attribute: AttrKey; outcome: string; xp: number; learning: string | null }[];
  challenges: string[]; learnings: string[]; recommendations: string[];
  notes: { wins: string | null; challenges: string | null; insight: string | null } | null;
}
interface History { attributes: Record<string, { date: string; development: number; xp: number; level: number }[]>; days: { date: string; core_planned: number; core_cleared: number; quests_recorded: number; xp: number }[] }

export default function ChroniclePage() {
  const { tab = "week" } = useParams();
  if (tab !== "day" && !TABS.some(([t]) => t === tab)) return <Navigate to="/chronicle" replace />;
  return (
    <>
      <div className="topbar"><h1 className="h1">Chronicle</h1></div>
      <nav className="tabs" aria-label="Chronicle views">{TABS.map(([t, l]) => <Link key={t} to={t === "week" ? "/chronicle" : `/chronicle/${t}`} aria-current={tab === t ? "page" : undefined}>{l}</Link>)}</nav>
      {tab === "week" && <WeekView />}
      {tab === "day" && <ReflectionView />}
      {tab === "history" && <HistoryView />}
      {tab === "log" && <LogView />}
      {tab === "titles" && <TitlesView />}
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
              <div className="meta"><span>+{r.data.xp} XP</span><span>{r.data.completed.length} quest{r.data.completed.length === 1 ? "" : "s"}</span></div></div>
            {r.data.attributes_touched.length > 0 && <div className="row">{r.data.attributes_touched.map((a) => <span key={a} className="tag" style={{ ...acStyle(a), color: ATTR[a].color }}><Glyph k={a} size={12} />{ATTR[a].name}</span>)}</div>}
            {r.data.completed.length > 0 && <div>{r.data.completed.map((c, i) => (
              <div key={i} className="xpline" style={acStyle(c.attribute)}><span>{c.title} {c.outcome === "partial" && <span className="faint">· partly</span>}</span><b>+{c.xp}</b></div>))}</div>}
            {r.data.learnings.length > 0 && <div><div className="tiny dim">What you learned</div><ul className="notes">{r.data.learnings.map((l, i) => <li key={i}>{l}</li>)}</ul></div>}
            {r.data.recommendations.length > 0 && <div className="banner"><div className="tiny dim">For tomorrow</div><ul className="notes">{r.data.recommendations.map((l, i) => <li key={i}>{l}</li>)}</ul></div>}
          </>}
          {r.error && <p className="err" role="alert">{issues(r.error)}</p>}
        </div>
      </Win>
      <Win title="Your notes">
        <div className="winbody stack">
          {([["wins", "What went well?"], ["challenges", "What was hard, if anything?"], ["insight", "One thing to carry forward"]] as const).map(([k, l]) => (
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
  start: string; end: string; cleared: number; partial: number; minutes: number; days_shown_up: number;
  lanes: { attribute: AttrKey; minutes: number; previous: number; touches: number }[];
  moved: string[]; milestones: string[]; carry_forward: string[]; kept: { id: string; note: string; date: string } | null; north_star_drafts: string[];
}

function WeekView() {
  const today = todayLocal();
  const [day, setDay] = useState(today);
  const r = useQuery({ queryKey: ["week", day], queryFn: () => api<Week>(`/reviews/week/${day}`) });
  const s = useStatus().data;
  const ins = useInsights().data ?? [];
  const w = r.data;
  if (!w) return r.error ? <div className="banner warn" role="alert">{issues(r.error)}</div> : <div className="loading">Loading…</div>;
  const now = w.end >= today, lanes = w.lanes.filter((l) => l.minutes || l.touches), max = Math.max(1, ...w.lanes.map((l) => l.minutes));
  const moved = [...w.milestones.map((x) => `Milestone: ${x}`), ...(now ? ins.filter((i) => ["positive", "info"].includes(i.tone)).slice(0, 2).map((i) => i.title) : []), ...new Set(w.moved)].slice(0, 6);
  const step = <span className="row" style={{ gap: 4 }}><button type="button" className="btn ghost sm" onClick={() => setDay(shift(w.start, -7))} aria-label="Previous week">‹</button>
    <button type="button" className="btn ghost sm" disabled={now} onClick={() => setDay(shift(w.start, 7))} aria-label="Next week">›</button></span>;
  const n = w.cleared + w.partial;
  return (
    <div className="grid-side">
      <div className="stack">
        <Win title={now ? "This week" : `${fmtDate(w.start)} – ${fmtDate(w.end)}`} aside={step}><div className="winbody stack">
          {n ? <div><h2 className="h2">{w.cleared} quest{w.cleared === 1 ? "" : "s"} cleared</h2><div className="meta">{s && now && <span>{s.days_shown_up} day{s.days_shown_up === 1 ? "" : "s"} you’ve shown up, in all</span>}{w.partial > 0 && <span>{w.partial} partly done</span>}</div></div>
            : <p style={{ margin: 0 }}>{now ? "Your week starts here." : "A quieter week. Nothing to add."}</p>}
          {moved.length > 0 && <div><div className="tiny dim">What moved</div><ul className="notes">{moved.map((x) => <li key={x}>{x}</li>)}</ul></div>}
          {w.carry_forward.length > 0 && <div><div className="tiny dim">What you wanted to carry forward</div><ul className="notes">{w.carry_forward.map((x) => <li key={x}>{x}</li>)}</ul></div>}
          <Link className="small" to="/chronicle/day">Write about today</Link></div></Win>
        {w.kept && <Kept m={w.kept} />}
        {now && w.north_star_drafts.length > 0 && <NorthStarDrafts drafts={w.north_star_drafts} mine={s?.north_star?.statement ?? null} />}
      </div>
      {lanes.length > 0 && <Win title="Where your time went" aside={`${w.minutes} min`}><div className="winbody stack">
        <div className="shares">{lanes.map((l) => <div key={l.attribute} style={acStyle(l.attribute)}><Glyph k={l.attribute} size={20} /><span>{ATTR[l.attribute].name}</span><span className="m">{l.minutes} min</span><Bar fraction={l.minutes / max} attr={l.attribute} />
          {l.touches > 0 && <span className="tiny dim" style={{ gridColumn: "1 / -1", fontWeight: 400 }}>touched by {l.touches} more</span>}</div>)}</div>
        {lanes.some((l) => l.touches) && <p className="tiny dim" style={{ margin: 0 }}>A touch shows a second lane that a quest helped. It earns no XP, so nothing counts twice.</p>}</div></Win>}
    </div>
  );
}

function Kept({ m }: { m: NonNullable<Week["kept"]> }) {
  const refresh = useRefreshAll();
  const toast = useToast();
  const hide = async () => { try { await api(`/moments/${m.id}/hide`, { method: "POST" }); refresh(); toast("Hidden for good."); } catch (e) { toast(issues(e), true); } };
  return <Win title="A kept moment" className="kept"><div className="winbody stack"><blockquote>“{m.note}”</blockquote><div className="small dim">Your words, {fmtDate(m.date)}</div>
    <button type="button" className="btn ghost sm" style={{ alignSelf: "flex-start", paddingLeft: 0 }} onClick={hide}>Hide for good</button></div></Win>;
}

/** Three first drafts from what the Player did (ONB-03). Never scored, and "Not yet" is a full answer. */
function NorthStarDrafts({ drafts, mine }: { drafts: string[]; mine: string | null }) {
  const refresh = useRefreshAll();
  const toast = useToast();
  const [own, setOwn] = useState<string | null>(null);
  const [err, setErr] = useState("");
  const save = async (statement: string) => { try { await api("/north-star", { method: "PUT", body: { statement } }); refresh(); toast("Your North Star is set. Change it whenever you like."); } catch (e) { toast(issues(e), true); } };
  const later = async () => { try { await api("/north-star/later", { method: "POST" }); refresh(); } catch (e) { toast(issues(e), true); } };
  return (
    <section id="north-star" style={{ scrollMarginTop: 12 }}><Win title="Your North Star"><div className="winbody stack">{own !== null ? <>
      <div className="field"><label htmlFor="ns-own">In your own words</label><input id="ns-own" type="text" maxLength={120} autoFocus value={own} aria-invalid={!!err} onChange={(e) => { setOwn(e.target.value); setErr(""); }} /></div>
      {err && <p className="err" role="alert" style={{ margin: 0 }}>{err}</p>}
      <div className="row"><button type="button" className="btn primary" onClick={() => own.trim() ? save(own.trim()) : setErr("Write a few words first. You can change them later.")}>Save</button><button type="button" className="btn ghost" onClick={() => setOwn(null)}>Back</button></div>
    </> : <>
      <p style={{ margin: 0 }}>These come from the quests you’ve been clearing. Pick one that fits, or none.</p>
      {drafts.map((d) => <button key={d} type="button" className={`star ${d === mine ? "mine" : ""}`} onClick={() => save(d)}>{d}{d === mine && <span className="tiny dim" style={{ display: "block", fontFamily: "var(--f-body)", marginTop: 4 }}>You wrote this on day one. Does it still fit?</span>}</button>)}
      <div className="row"><button type="button" className="btn" onClick={() => setOwn("")}>I’ll write my own</button><button type="button" className="btn ghost" onClick={later}>Not yet</button></div></>}</div></Win></section>
  );
}

function HistoryView() {
  const [range, setRange] = useState(84);
  const to = todayLocal();
  const h = useQuery({ queryKey: [...keys.history, range], queryFn: () => api<History>(`/progress/history?from=${shift(to, -range)}&to=${to}`) });
  const [hidden, setHidden] = useState<AttrKey[]>([]);
  if (!h.data) return h.isLoading ? <div className="loading">Loading…</div> : <div className="banner warn">{issues(h.error)}</div>;
  const series = ATTR_ORDER.filter((k) => !hidden.includes(k)).map((k) => ({ name: ATTR[k].name, color: ATTR[k].color, points: (h.data.attributes[k] ?? []).map((p) => ({ x: p.date, y: p.development })) }));
  const days = h.data.days;
    const maxXp = Math.max(50, ...days.map((d) => d.xp));
  return (
    <div className="stack">
      <Win title="Development" aside={<Seg label="Range" value={range} onChange={setRange} options={[{ value: 7, label: "7d" }, { value: 28, label: "28d" }, { value: 84, label: "12w" }, { value: 365, label: "1y" }]} />}>
        <div className="winbody stack">
          <div className="row">{ATTR_ORDER.map((k) => <button key={k} type="button" className="chip" style={acStyle(k)} aria-pressed={!hidden.includes(k)}
            onClick={() => setHidden((x) => x.includes(k) ? x.filter((y) => y !== k) : [...x, k])}><Glyph k={k} size={12} />{ATTR[k].name}</button>)}</div>
          <LineChart series={series} height={200} label={`Development by lane, last ${range} days`} />
        </div>
      </Win>
      <Win title="Days">
        <div className="winbody">
          {days.length === 0 ? <p className="empty" style={{ margin: 0 }}>Day summaries appear once a day has closed.</p> : (
            <LineChart label="XP per day" max={maxXp} series={[{ name: "XP", color: "var(--accent)", points: days.map((d) => ({ x: d.date, y: d.xp })) }]} />)}
          {days.length > 0 && <div style={{ marginTop: 10 }}>{days.filter((d) => d.quests_recorded > 0).slice(-7).reverse().map((d) => (
            <div key={d.date} className="xpline"><span>{fmtDate(d.date)} · {d.quests_recorded} quest{d.quests_recorded === 1 ? "" : "s"}</span><b>+{d.xp}</b></div>))}</div>}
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
    <Win title="System log" aside={<select aria-label="Filter by lane" value={attr} onChange={(e) => setAttr(e.target.value)} style={{ width: "auto", padding: "4px 8px" }}>
      <option value="">All</option>{ATTR_ORDER.map((k) => <option key={k} value={k}>{ATTR[k].name}</option>)}</select>}>
      <div className="winbody tight">{log.isLoading ? <div className="loading">Loading…</div> : <LogList items={items} />}</div>
    </Win>
  );
}

function TitlesView() {
  const a = useAchievements();
  const s = useStatus().data;
  const refresh = useRefreshAll();
  const toast = useToast();
  if (!a.data) return <div className="loading">{a.error ? issues(a.error) : "Loading…"}</div>;
  const show = async (title: string) => { try { await api("/me", { method: "PATCH", body: { title } }); refresh(); toast(`“${title}” is on your Player window.`); } catch (e) { toast(issues(e), true); } };
  return (
    <Win title="Your titles" className="kept"><div className="winbody stack">
      {a.data.length === 0 && <p className="empty" style={{ margin: 0 }}>Your story starts with your first quest.</p>}
      {a.data.map((x) => <div key={x.code} className="row" style={{ flexWrap: "nowrap" }}><Emblem size={52} stage={s?.emblem.stage ?? 1} />
        <div style={{ flex: 1, minWidth: 0 }}><b className="ptitle" style={{ fontSize: 17, fontFamily: "var(--f-disp)" }}>{x.title}</b><div className="small dim">{x.description}</div></div>
        {s && (s.player.title === x.title ? <span className="tiny dim">Showing</span> : <button type="button" className="btn ghost sm" onClick={() => show(x.title)}>Show this one</button>)}</div>)}</div></Win>
  );
}
