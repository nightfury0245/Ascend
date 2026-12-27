import { Link, useNavigate } from "react-router-dom";
import { api, issues } from "../api/client";
import { useRefreshAll, useStatus } from "../api/hooks";
import { envelope, setJourneyQuest, track } from "../api/track";
import type { AttrKey, PlanItem, Quest, Status } from "../api/types";
import { BreakBanner, WelcomeBack } from "../components/Returning";
import { QuestRow } from "../components/QuestRow";
import { Dia, useQuestFlow } from "../flows/QuestFlow";
import { ATTR, Bar, Emblem, Glyph, Radar, STRENGTH, Typewriter, Win, acStyle, fmtTime, rangeLabel, useToast } from "../components/ui";
import { useState } from "react";

export const MODE_LABEL: Record<string, string> = { normal: "Normal day", low_energy: "Low-energy day", minimum: "A small day", recovery: "A light day", rest: "Rest day" };
const OPEN = ["planned", "in_progress", "paused"];
const todays = (s: Status) => s.today.items.filter((i) => i.role !== "exploration" || s.today.daily_clear);

/** The one quest to show first: one in progress, today's next, today's sealed extra once it opens, then the week. */
export function nextUp(s: Status): { q: Quest; item: PlanItem | null; kind: "running" | "today" | "extra" } | null {
  const active = s.active_quests[0];
  if (active) return { q: active, item: null, kind: "running" };
  const open = todays(s).filter((i) => OPEN.includes(i.quest.status));
  const shaped = open.find((i) => i.quest.shaped), anyDone = s.today.items.some((i) => i.quest.status === "done");
  const item = (shaped && anyDone ? shaped : open.find((i) => !i.quest.shaped) ?? shaped) ?? null;     // the way back comes right after something they enjoy
  if (item) return { q: item.quest, item, kind: "today" };
  return s.today.week[0] ? { q: s.today.week[0], item: null, kind: s.today.items.some((i) => i.quest.status === "done") ? "extra" : "today" } : null;
}

function greeting(s: Status): string {
  const name = s.player.name, open = todays(s).filter((i) => OPEN.includes(i.quest.status)).length;
  if (s.activation) return `Welcome, ${name}. One small real step to begin.`;
  if (s.break) return `Enjoy your break, ${name}.`;
  if (s.welcome_back) return `Good to see you, ${name}.`;
  if (s.today.mode === "rest") return `Rest day, ${name}. The day is yours.`;
  if (open) return `${open} quest${open === 1 ? "" : "s"} today, ${name}. The next one is ready.`;
  if (s.today.items.some((i) => i.quest.status === "done")) return "Today’s quests are clear. Anything more is a bonus.";
  return s.today.week.length ? `Welcome, ${name}. ${s.today.week.length} small quest${s.today.week.length === 1 ? "" : "s"}, any time this week.` : `Welcome, ${name}. The day is open.`;
}

export default function StatusPage() {
  const status = useStatus();
  if (status.isLoading) return <div className="loading">[System] Loading status…</div>;
  if (status.error || !status.data) return <div className="banner warn" role="alert">{issues(status.error)} <button className="btn sm" onClick={() => status.refetch()}>Retry</button></div>;
  const s = status.data;
  const next = nextUp(s);
  return (
    <>
      <h1 className="sr">Status</h1>
      <div className="topbar"><span className="daystamp">{new Date().toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" }).toUpperCase()}</span><Typewriter text={`[System] ${greeting(s)}`} /></div>
      <div className="grid-status">
        <div className="stack">
          <div className="o1">{s.spotlight_question ? <Question q={s.spotlight_question} /> : s.activation && !s.active_quests.length ? <FirstStep a={s.activation} />
            : s.break ? <BreakBanner b={s.break} /> : s.welcome_back ? <WelcomeBack w={s.welcome_back} /> : <NextUp next={next} />}</div>
          {!s.activation && !s.break && s.lane_suggestions[0] && <div className="o2"><LaneSuggestion o={s.lane_suggestions[0]} /></div>}
          {!s.activation && !s.break && !s.welcome_back && <Later s={s} skip={next?.q.id} />}
          {s.path && <div className="o5"><PathCard p={s.path} /></div>}
        </div>
        <div className="stack">
          <div className="o3"><PlayerWindow s={s} /></div>
          <div className="o6"><Link className={`northstar ${s.north_star ? "" : "soft"}`} to={s.north_star_drafts.length ? "/chronicle#north-star" : "/player#north-star"}>
            <span className="l">North Star</span><span className="t">{s.north_star?.statement ?? (s.north_star_drafts.length ? "Three first drafts are ready" : "Taking shape from what you do")}</span></Link></div>
        </div>
      </div>
    </>
  );
}

function NextUp({ next }: { next: ReturnType<typeof nextUp> }) {
  const flow = useQuestFlow();
  const refresh = useRefreshAll();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  if (!next) return <Win title="All clear"><div className="winbody"><p style={{ margin: 0 }}>Nothing is waiting. The rest of the day is yours.</p></div></Win>;
  const { q, item, kind } = next, running = kind === "running";
  const go = async (fn: () => Promise<unknown>) => { setBusy(true); try { await fn(); } catch (e) { toast(issues(e), true); } finally { setBusy(false); } };
  const start = () => go(() => flow.start(q));
  return (
    <Win title={running ? (q.status === "paused" ? "Paused" : "In progress") : kind === "extra" ? "If you’d like one more" : "Do this next"} attr={q.attribute} className="nextw">
      <div className="winbody stack">
        {kind === "extra" && <div className="small" style={{ color: "var(--good)" }}>Today’s quests are clear. This one can wait.</div>}
        {q.shaped?.after && <div className="small dim">Right after “{q.shaped.after}”</div>}
        <div className="row" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}><Dia k={q.attribute} />
          <div><button type="button" className="nx h2" onClick={() => flow.open(q)}>{q.title}</button>
            <div className="meta"><span>{ATTR[q.attribute].name}</span><span>{item?.minutes ?? q.estimated_minutes} min</span>{item?.timed && <span>{fmtTime(item.start_at)}</span>}</div></div></div>
        {q.shaped && q.description && <p style={{ margin: 0 }}>{q.description}</p>}
        {q.shaped && !running ? <div className="row">
          <button type="button" className="btn primary lg" disabled={busy} onClick={start}>Start quest</button>
          <button type="button" className="btn lg" disabled={busy} onClick={() => go(async () => { await api(`/quests/${q.id}/not-today`, { method: "POST" }); refresh(); })}>Not today</button></div>
          : <button type="button" className="btn primary lg wide" disabled={busy} onClick={() => running && q.status !== "paused" ? flow.focus(q) : start()}>{running ? (q.status === "paused" ? "Resume" : "Open") : "Start quest"}</button>}
        {q.shaped && <details className="personal"><summary style={{ minHeight: 44, padding: "10px 0" }}>Why this quest?</summary><p className="small dim" style={{ margin: 0 }}>{q.shaped.why}</p></details>}
      </div>
    </Win>
  );
}

/** The first mission, or the short scan that leads to it for Work & Contribution. */
function FirstStep({ a }: { a: NonNullable<Status["activation"]> }) {
  const flow = useQuestFlow();
  const refresh = useRefreshAll();
  const nav = useNavigate();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const live = a.quest && OPEN.includes(a.quest.status) ? a.quest : null;
  const scan = !live && a.scan?.lane === "work" ? a.scan : null, m = a.mission;
  const run = async (fn: () => Promise<unknown>) => { setBusy(true); try { await fn(); } catch (e) { toast(issues(e), true); } finally { setBusy(false); } };
  const begin = () => run(async () => {
    if (live) return flow.open(live);
    const event = envelope({ event_name: "activation.primary_cta_activated", screen_id: "activation", cta_id: "start_mission", result: "accepted", context: { lane: m!.lane } });
    const { quest } = await api<{ quest: Quest }>("/activation/mission", { method: "POST", body: { lane: m!.lane, event } });
    setJourneyQuest(quest.id); refresh(); flow.open(quest);
  });
  const leave = () => run(async () => { await track({ event_name: "activation.exited", screen_id: "activation", cta_id: "exit_tutorial", result: "dismissed", reason_code: "know_the_app" }); refresh(); });
  const lane: AttrKey = live?.attribute ?? scan?.lane ?? m?.lane ?? "body";
  if (!live && !scan && !m) return null;
  return (
    <Win title="Your first mission" attr={lane} className="nextw">
      <div className="winbody stack">
        <div className="row" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}><Dia k={lane} />
          <div><h3 className="h2">{live?.title ?? scan?.title ?? m!.title}</h3><div className="meta"><span>{ATTR[lane].name}</span>{!scan && <span>{live?.estimated_minutes ?? m!.minutes} min</span>}</div></div></div>
        <p style={{ margin: 0 }}>{scan ? "One choice, then a first mission." : live?.description ?? m!.description}</p>
        <button type="button" className="btn primary lg wide" disabled={busy} onClick={scan ? () => nav("/scan/work") : begin}>{scan ? "Open" : "Start"}</button>
        <button type="button" className="btn ghost sm" style={{ alignSelf: "center" }} disabled={busy} onClick={leave}>Look around first</button>
      </div>
    </Win>
  );
}

/** Sometimes the focus has changed, and that is fine (ADAPT-03). */
function Question({ q }: { q: NonNullable<Status["spotlight_question"]> }) {
  const refresh = useRefreshAll();
  const toast = useToast();
  const pick = async (choice: "focus" | "enjoying" | "both", said: string) => {
    try { await api("/spotlight", { method: "POST", body: { choice } }); refresh(); toast(said); } catch (e) { toast(issues(e), true); }
  };
  const tile = (k: AttrKey, choice: "focus" | "enjoying") => (
    <button type="button" className="tile" style={acStyle(k)} onClick={() => pick(choice, `${ATTR[k].name} is set to Strong.`)}>
      <span className="tile-ic"><Glyph k={k} size={30} /></span><span className="tile-l">{ATTR[k].name}</span><span className="tile-s">{ATTR[k].subtitle}</span></button>);
  return (
    <Win title="A question"><div className="winbody stack"><h2 className="h1">Where would you like your energy?</h2><p className="lede" style={{ margin: 0 }}>It’s yours to choose, whenever you like.</p>
      <div className="tiles two">{tile(q.enjoying, "enjoying")}{tile(q.lane, "focus")}</div>
      <button type="button" className="btn lg wide" onClick={() => pick("both", "Both are set to Strong.")}>Both</button></div></Win>
  );
}

function LaneSuggestion({ o }: { o: Status["lane_suggestions"][number] }) {
  const refresh = useRefreshAll();
  const toast = useToast();
  const answer = async (yes: boolean) => {
    try { await api(`/lanes/suggestions/${o.id}/${yes ? "accept" : "dismiss"}`, { method: "POST" }); refresh(); if (yes) toast(`${o.name} is now ${o.to_strength}.`); } catch (e) { toast(issues(e), true); }
  };
  return (
    <div className="banner" style={acStyle(o.attribute)}><b>[System] {o.name} is picking up</b><div className="small dim" style={{ marginTop: 2 }}>{o.reason}</div>
      <div className="row" style={{ marginTop: 10 }}><button type="button" className="btn sm" onClick={() => answer(true)}>Turn it up</button><button type="button" className="btn ghost sm" onClick={() => answer(false)}>Not now</button></div></div>
  );
}

function Later({ s, skip }: { s: Status; skip?: string }) {
  const rest = todays(s).filter((i) => OPEN.includes(i.quest.status) && i.quest.id !== skip);
  if (!rest.length) return null;
  return <div className="o4"><Win title="Later today" aside={<Link to="/quests">All quests</Link>}><div className="qlist">{rest.slice(0, 3).map((i) => <QuestRow key={i.id} q={i.quest} minutes={i.minutes} start={i.timed ? fmtTime(i.start_at) : undefined} />)}</div></Win></div>;
}

export function PathCard({ p }: { p: NonNullable<Status["path"]> }) {
  return (
    <Link to={`/path/${p.goal_id}`} className="win pathc" style={{ ...acStyle(p.attribute), textDecoration: "none" }}><div className="winbody stack" style={{ gap: 6 }}>
      <span className="tiny dim">Where you’re heading</span><b className="h2">{p.title}</b>
      {p.total > 0 && <div className="prog" role="img" aria-label={`${p.done} of ${p.total} steps`}>{Array.from({ length: p.total }, (_, i) => <i key={i} className={i < p.done ? "on" : ""} />)}</div>}
      {p.range && <span className="small"><span className="dim">{p.first_guess ? "First guess" : "Most likely"}</span> {rangeLabel(p.range)}</span>}
    </div></Link>
  );
}

function PlayerWindow({ s }: { s: Status }) {
  const nav = useNavigate();
  const p = s.player;
  return (
    <Win title="Player" aside={<Link to="/lanes">Lanes</Link>}>
      <div className="winbody stack">
        <div className="ident"><div className="lvl"><small>LEVEL</small><b>{p.level}</b></div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div className="row" style={{ flexWrap: "nowrap" }}><b style={{ fontSize: 19, overflow: "hidden", textOverflow: "ellipsis" }}>{p.name}</b><span className="rank" style={{ fontSize: 15 }} aria-label={`Rank ${p.rank}`}>{p.rank}</span></div>
            <div className="ptitle">{p.title}</div><Bar fraction={p.xp.into_level / Math.max(1, p.xp.for_next)} />
            <div className="tiny dim num" style={{ marginTop: 4 }}>{p.xp.into_level} / {p.xp.for_next} XP</div></div>
          <Emblem stage={s.emblem.stage} /></div>
        <Radar data={s.radar} onSelect={(k) => nav(`/lanes/${k}`)} />
        <p className="tiny dim" style={{ margin: "-6px 0 0", textAlign: "center" }}>{s.radar.some((r) => STRENGTH[r.priority].level > 1) ? "A bigger ring means more of your time right now." : "A little of everything this week."}</p>
        <div className="alist desk">{s.radar.map((r) => (
          <Link key={r.attribute} className="arow" to={`/lanes/${r.attribute}`} style={acStyle(r.attribute)}><Glyph k={r.attribute} /><span className="n">{r.name}</span><span className="spacer" /><span className="lv">Lv</span><span className="s">{r.level}</span></Link>))}</div>
      </div>
    </Win>
  );
}
