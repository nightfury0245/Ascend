/* The quest flow: add → brief → focus run → debrief → reward → cinematics.
   Every overlay in the app that acts on a single quest lives here so the rules stay in one place. */
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ApiError, api, issues, newKey } from "../api/client";
import { trackQuest } from "../api/track";
import { useAttribute, useAttributes, useComplete, useGoals, useQuestAction, useQuests, useRefreshAll, useStatus } from "../api/hooks";
import type { AttrKey, ProgressResult, Quest, QuestSupport, Title } from "../api/types";
import { ATTR_ORDER } from "../api/types";
import { playQuestSound, prepareQuestSound } from "../components/questSound";
import { QuestStartPlan } from "../components/QuestStartPlan";
import { ATTR, Emblem, Glyph, Icon, STRENGTH, Seg, acStyle, cap, dayFrom, dayLabel, todayLocal, useDialog, useToast } from "../components/ui";

export type QuestDefaults = Partial<Pick<Quest, "attribute" | "goal_id" | "milestone_id" | "skill_id" | "kind" | "title">>;
/** A quest that exists only once the Player says when. */
export interface Draft extends QuestDefaults { title: string; attribute: AttrKey; estimated_minutes: number; description?: string }

type View =
  | { k: "add"; d: QuestDefaults }
  | { k: "when"; q: Quest | null; draft?: Draft }
  | { k: "brief"; q: Quest }
  | { k: "focus"; q: Quest }
  | { k: "debrief"; q: Quest; minutes: number }
  | { k: "reward"; r: ProgressResult }
  | { k: "titles"; list: Title[]; then: string | null }
  | { k: "advanced"; r: ProgressResult; i: number }
  | { k: "cancel"; q: Quest }
  | { k: "edit"; q: Quest | null; defaults: QuestDefaults };

interface Flow {
  open: (q: Quest) => void; focus: (q: Quest) => void; create: (d?: QuestDefaults) => void; edit: (q: Quest) => void;
  schedule: (d: Draft) => void; title: (t: Title, then?: string) => void; start: (q: Quest) => Promise<void>;
}
const Ctx = createContext<Flow>({ open: () => {}, focus: () => {}, create: () => {}, edit: () => {}, schedule: () => {}, title: () => {}, start: async () => {} });
export const useQuestFlow = () => useContext(Ctx);

const KIND_LABEL: Record<string, string> = { main: "Main quest", daily: "Daily quest", side: "Side quest", challenge: "Challenge", exploration: "Exploration" };
export const kindLabel = (q: Quest) => (q.is_trial ? "Trial" : KIND_LABEL[q.kind] ?? q.kind);
const ACTIVE = ["planned", "in_progress", "paused"];
const isAwakening = (c: { from: string }) => c.from.toLowerCase() === "undiscovered";
const advances = (r: ProgressResult) => r.skill_changes.filter((c) => !isAwakening(c));

export function elapsedSeconds(q: Quest, now = Date.now()): number {
  const live = q.status === "in_progress" && q.resumed_at ? Math.max(0, (now - new Date(q.resumed_at).getTime()) / 1000) : 0;
  return Math.floor(q.active_seconds + live);
}

export function QuestFlowProvider({ children }: { children: ReactNode }) {
  const [view, setView] = useState<View | null>(null);
  const refresh = useRefreshAll();
  const nav = useNavigate();
  const toast = useToast();
  const close = useCallback(() => setView(null), []);
  const flow = useMemo<Flow>(() => ({
    open: (q) => setView(q.status === "in_progress" ? { k: "focus", q } : { k: "brief", q }),
    focus: (q) => setView({ k: "focus", q }),
    create: (d = {}) => setView({ k: "add", d }),
    edit: (q) => setView({ k: "edit", q, defaults: {} }),
    schedule: (draft) => setView({ k: "when", q: null, draft }),
    title: (t, then) => setView({ k: "titles", list: [t], then: then ?? null }),
    start: async (q) => {
      try {
        const nq = await api<Quest>(`/quests/${q.id}/start`, { method: "POST", idempotencyKey: newKey() });
        trackQuest("quest.started", "quest_brief", q.id, { lane: q.attribute });
        refresh();
        setView({ k: "focus", q: nq });
      } catch (e) { toast(issues(e), true); }
    },
  }), []);  // eslint-disable-line react-hooks/exhaustive-deps

  /** After the receipt: skills that advanced, then any title, then back to Status. */
  const after = (r: ProgressResult, i = 0) => {
    if (r.activation_mission && i === 0) void api("/activation/finish", { method: "POST" }).then(() => refresh()).catch(() => undefined);
    if (i < advances(r).length) return setView({ k: "advanced", r, i });
    if (r.achievements.length) return setView({ k: "titles", list: r.achievements, then: "/" });
    close();
    nav("/");
  };

  useEffect(() => {
    if (!view || ["reward", "titles", "advanced"].includes(view.k)) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [view, close]);

  let overlay: ReactNode = null;
  if (view?.k === "add") overlay = <AddSheet defaults={view.d} setView={setView} close={close} />;
  if (view?.k === "when") overlay = <WhenSheet q={view.q} draft={view.draft} close={close} />;
  if (view?.k === "brief") overlay = <Brief q={view.q} setView={setView} close={close} />;
  if (view?.k === "focus") overlay = <Focus q={view.q} setView={setView} close={close} />;
  if (view?.k === "debrief") overlay = <Debrief q={view.q} minutes={view.minutes} close={close}
    onDone={(r) => { if (r.safety?.help_card) { close(); nav("/help"); } else setView({ k: "reward", r }); }} />;
  if (view?.k === "reward") overlay = <Reward r={view.r} onNext={() => after(view.r)} />;
  if (view?.k === "advanced") overlay = <Advanced c={advances(view.r)[view.i]} onNext={() => after(view.r, view.i + 1)} />;
  if (view?.k === "titles") overlay = <TitleCine key={view.list[0].code} t={view.list[0]} last={view.list.length === 1} onNext={() => {
    if (view.list.length > 1) return setView({ ...view, list: view.list.slice(1) });
    close();
    if (view.then) nav(view.then);
  }} />;
  if (view?.k === "cancel") overlay = <Cancel q={view.q} close={close} />;
  if (view?.k === "edit") overlay = <QuestEditor q={view.q} defaults={view.defaults} close={close} />;

  return <Ctx.Provider value={flow}>{children}{overlay}</Ctx.Provider>;
}

/* ------------------------------------------------------------------ shared bits */

export function Sheet({ title, attr, onClose, children, label }: { title: string; attr?: AttrKey | null; onClose: () => void; children: ReactNode; label?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useDialog(ref);
  return (
    <div className="scrim" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="sheet win" style={acStyle(attr)} role="dialog" aria-modal="true" aria-label={label ?? title} tabIndex={-1} ref={ref}>
        <div className="winhead"><span className="gem" /><h2>{title}</h2>
          <button type="button" className="btn ghost sm" style={{ marginLeft: "auto" }} onClick={onClose} aria-label="Close">Close</button></div>
        <div className="winbody stack">{children}</div>
      </div>
    </div>
  );
}

export function QuestMeta({ q }: { q: Quest }) {
  return (
    <div className="meta">
      <span className={q.kind === "challenge" || q.is_trial ? "chal" : q.kind === "exploration" ? "expl" : q.kind === "main" ? "core" : ""}>{kindLabel(q)}</span>
      <span>{ATTR[q.attribute].name}{q.skill_name ? ` · ${q.skill_name}` : ""}</span>
      <span>{q.estimated_minutes} min</span>
      {q.goal_title && <span>{q.goal_title}</span>}
      {q.host_category && <span className="slot">In your {q.host_category} time</span>}
    </div>
  );
}
export const Dia = ({ k, size = 18 }: { k: AttrKey; size?: number }) => <span className="dia" style={acStyle(k)}><Glyph k={k} size={size} /></span>;

const pad = (n: number) => String(n).padStart(2, "0");
const clock = (s: number) => `${pad(Math.floor(s / 60))}:${pad(s % 60)}`;

/* ------------------------------------------------------------------ when: today, another day or the library */

type When = "today" | "date" | "library";
const whenButton = (w: When, day: string) => w === "today" ? "Add to today" : w === "library" ? "Save to library" : `Schedule for ${day === dayFrom(1) ? "tomorrow" : dayLabel(day)}`;
const whenDone = (w: When, day: string) => w === "today" ? "Added to today." : w === "library" ? "Saved to your library." : `Scheduled for ${day === dayFrom(1) ? "tomorrow" : dayLabel(day)}.`;
const whenPage = (w: When) => w === "today" ? "/quests" : w === "library" ? "/quests/library" : "/quests/next";
const whenBody = (w: When, day: string) => ({ in_library: w === "library", scheduled_date: w === "today" ? todayLocal() : w === "date" ? day : null });

function WhenPicker({ when, day, minutes, onWhen, onDay }: { when: When; day: string; minutes: number; onWhen: (w: When) => void; onDay: (d: string) => void }) {
  const s = useStatus();
  const load = (s.data?.today.items ?? []).filter((i) => ACTIVE.includes(i.quest.status)).reduce((t, i) => t + i.minutes, 0);
  return (
    <>
      <div className="field"><span className="label">When?</span>
        <div className="tiles three when">{([["today", "Today", "today"], ["date", "Another day", "calendar"], ["library", "Library", "library"]] as const).map(([k, l, i]) => (
          <button key={k} type="button" className="tile" aria-pressed={when === k} onClick={() => onWhen(k)}><span className="tile-ic"><Icon name={i} /></span><span className="tile-l">{l}</span></button>))}</div></div>
      {when === "date" ? (
        <div className="row">{[1, 2, 3].map((n) => <button key={n} type="button" className="chip" aria-pressed={day === dayFrom(n)} onClick={() => onDay(dayFrom(n))}>{dayLabel(dayFrom(n))}</button>)}
          <input type="date" aria-label="Pick a date" min={dayFrom(1)} value={day} style={{ width: "auto", flex: "1 1 140px" }} onChange={(e) => { if (e.target.value >= dayFrom(1)) onDay(e.target.value); }} /></div>
      ) : <p className="small dim" style={{ margin: 0 }}>{when === "today" ? `It goes straight into today, which becomes about ${load + minutes} minutes.` : "It waits in your library until you pick it. Ascend won’t schedule it for you."}</p>}
    </>
  );
}

function useWhen(first: When = "today") {
  const [when, setWhen] = useState<When>(first);
  const [day, setDay] = useState(dayFrom(1));
  return { when, day, setWhen, setDay };
}

function WhenSheet({ q, draft, close }: { q: Quest | null; draft?: Draft; close: () => void }) {
  const w = useWhen(q ? "date" : "today");
  const refresh = useRefreshAll();
  const toast = useToast();
  const nav = useNavigate();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const it = q ?? draft!;
  const save = async () => {
    setBusy(true);
    try {
      if (q) await api(`/quests/${q.id}/when`, { method: "POST", body: { when: w.when, day: w.when === "date" ? w.day : null }, idempotencyKey: newKey() });
      else await api("/quests", { method: "POST", idempotencyKey: newKey(), body: { kind: "daily", ...draft, minimum_minutes: Math.min(draft!.estimated_minutes, 5), ...whenBody(w.when, w.day) } });
      refresh(); close(); nav(whenPage(w.when)); toast(whenDone(w.when, w.day));
    } catch (e) { setErr(issues(e)); setBusy(false); }
  };
  return (
    <Sheet title="Choose a time" attr={it.attribute} onClose={close} label={`Choose a time for ${it.title}`}>
      <h3 className="h2">{it.title}</h3>
      {q ? <QuestMeta q={q} /> : <div className="meta"><span>{ATTR[it.attribute].name}</span><span>{it.estimated_minutes} min</span></div>}
      <WhenPicker when={w.when} day={w.day} minutes={it.estimated_minutes} onWhen={w.setWhen} onDay={w.setDay} />
      {err && <p className="err" role="alert">{err}</p>}
      <button type="button" className="btn primary lg wide" disabled={busy} onClick={save}>{whenButton(w.when, w.day)}</button>
    </Sheet>
  );
}

/* ------------------------------------------------------------------ add a quest */

interface Suggestion { attribute: AttrKey; reason: string; source: string; skill: { id: string; name: string } | null }

function AddSheet({ defaults, setView, close }: { defaults: QuestDefaults; setView: (v: View) => void; close: () => void }) {
  const [title, setTitle] = useState(defaults.title ?? "");
  const [picked, setPicked] = useState<AttrKey | null>(defaults.attribute ?? null);
  const [hint, setHint] = useState<Suggestion | null>(null);
  const [choosing, setChoosing] = useState(false);
  const [minutes, setMinutes] = useState(15);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const w = useWhen();
  const input = useRef<HTMLInputElement>(null);
  const library = useQuests("in_library=true&status=planned,paused");
  const refresh = useRefreshAll();
  const toast = useToast();
  const nav = useNavigate();
  const text = title.trim();
  useEffect(() => { input.current?.focus(); }, []);
  useEffect(() => {
    if (text.length < 2) { setHint(null); return; }
    let live = true;
    const t = setTimeout(() => { api<Suggestion>("/lanes/suggest", { method: "POST", body: { title: text, kind: "quest" } }).then((r) => { if (live) setHint(r); }).catch(() => undefined); }, 220);
    return () => { live = false; clearTimeout(t); };
  }, [text]);
  const lane = picked ?? hint?.attribute ?? null;
  const skill = hint?.skill && hint.attribute === lane ? hint.skill : null;
  const save = async () => {
    if (!text) { setErr("Write what you’ll do first."); input.current?.focus(); return; }
    setBusy(true); setErr(null);
    try {
      const attribute = lane ?? (await api<Suggestion>("/lanes/suggest", { method: "POST", body: { title: text, kind: "quest" } })).attribute;
      await api("/quests", { method: "POST", idempotencyKey: newKey(), body: { title: text, attribute, kind: defaults.kind ?? "daily", skill_id: defaults.skill_id ?? skill?.id ?? null,
        goal_id: defaults.goal_id ?? null, milestone_id: defaults.milestone_id ?? null, estimated_minutes: minutes, minimum_minutes: Math.min(5, minutes), ...whenBody(w.when, w.day) } });
      refresh(); close(); nav(whenPage(w.when)); toast(whenDone(w.when, w.day));
    } catch (e) { setErr(issues(e)); setBusy(false); }
  };
  const n = library.data?.length ?? 0;
  return (
    <Sheet title="Add a quest" attr={text ? lane : null} onClose={close}>
      <div className="field"><label htmlFor="fq">What will you do?</label>
        <input id="fq" ref={input} type="text" maxLength={160} value={title} placeholder="Try: practice guitar" aria-invalid={!!err && !text} onChange={(e) => { setTitle(e.target.value); setErr(null); }}
          onKeyDown={(e) => { if (e.key === "Enter") void save(); }} /></div>
      <div id="sugg">
        {!text ? (
          <div className="field"><span className="label">No idea yet?</span>
            <div className="tiles two">
              <button type="button" className="tile" onClick={() => { close(); nav("/build"); }}><span className="tile-ic"><Icon name="build" /></span><span className="tile-l">Build one for me</span></button>
              <button type="button" className="tile" onClick={() => { close(); nav("/quests/library"); }}><span className="tile-ic"><Icon name="library" /></span><span className="tile-l">My library{n ? ` (${n})` : ""}</span></button>
            </div></div>
        ) : choosing ? (
          <div className="field"><span className="label">Which lane?</span>
            <div className="tiles two">{ATTR_ORDER.map((k) => <button key={k} type="button" className="tile" style={acStyle(k)} aria-pressed={k === lane} onClick={() => { setPicked(k); setChoosing(false); }}>
              <span className="tile-ic"><Glyph k={k} size={24} /></span><span className="tile-l">{ATTR[k].name}</span></button>)}</div></div>
        ) : lane && (
          <div className="lnl" style={acStyle(lane)}><Glyph k={lane} size={22} />
            <span aria-live="polite"><b>{ATTR[lane].name}{skill ? ` · ${skill.name}` : ""}</b><small>{picked ? "Your choice" : `Suggested, ${hint?.reason ?? ""}`}</small></span>
            <button type="button" className="btn sm" onClick={() => setChoosing(true)}>Change</button></div>
        )}
      </div>
      {text && <>
        <div className="field"><span className="label">About how long?</span><Seg full label="Minutes" value={minutes} onChange={setMinutes} options={[5, 15, 30, 45, 60].map((v) => ({ value: v, label: `${v} min` }))} /></div>
        <WhenPicker when={w.when} day={w.day} minutes={minutes} onWhen={w.setWhen} onDay={w.setDay} />
        <button type="button" className="btn primary lg wide" disabled={busy} onClick={save}>{whenButton(w.when, w.day)}</button>
        <button type="button" className="btn ghost sm" style={{ alignSelf: "center" }} onClick={() => setView({ k: "edit", q: null, defaults: { ...defaults, title: text, attribute: lane ?? undefined, skill_id: defaults.skill_id ?? skill?.id } })}>More options</button>
      </>}
      {err && <p className="err" role="alert" style={{ margin: 0 }}>{err}</p>}
    </Sheet>
  );
}

/* ------------------------------------------------------------------ brief */

function Brief({ q, setView, close }: { q: Quest; setView: (v: View) => void; close: () => void }) {
  const act = useQuestAction();
  const flow = useQuestFlow();
  const refresh = useRefreshAll();
  const toast = useToast();
  const nav = useNavigate();
  const lanes = useAttributes();
  const status = useStatus();
  const [err, setErr] = useState<string | null>(null);
  const active = ACTIVE.includes(q.status), done = q.status === "done";
  const elsewhere = active && (q.in_library || (!!q.scheduled_date && q.scheduled_date > todayLocal()));
  const first = !!status.data?.activation;
  const lane = lanes.data?.find((a) => a.key === q.attribute);
  useEffect(() => { trackQuest("quest.opened", "quest_brief", q.id, { lane: q.attribute }); }, [q.id, q.attribute]);
  const run = async (fn: () => Promise<unknown>) => { try { await fn(); } catch (e) { setErr(issues(e)); } };
  const today = () => run(async () => {
    await api(`/quests/${q.id}/when`, { method: "POST", body: { when: "today" }, idempotencyKey: newKey() });
    refresh(); close(); nav("/quests"); toast("Added to today.");
  });
  const notToday = () => q.shaped ? run(async () => { await api(`/quests/${q.id}/not-today`, { method: "POST", idempotencyKey: newKey() }); refresh(); close(); }) : setView({ k: "when", q });
  const criteria = q.completion_criteria.length ? q.completion_criteria : q.expected_outcome ? [q.expected_outcome] : [];
  return (
    <Sheet title={kindLabel(q)} attr={q.attribute} onClose={close} label={q.title}>
      <div className="row" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}><Dia k={q.attribute} /><div><h3 className="h2">{q.title}</h3><QuestMeta q={q} /></div></div>
      {q.description && <p style={{ margin: 0, whiteSpace: "pre-wrap" }}>{q.description}</p>}
      {criteria.length > 0 && <div className="banner"><span className="tiny dim">Clear when</span><ul className="notes" style={{ marginTop: 6 }}>{criteria.map((c) => <li key={c} style={{ color: "var(--ink)" }}>{c}</li>)}</ul></div>}
      {q.touches && <div className="touch" style={acStyle(q.touches)}><Glyph k={q.touches} size={22} /><span className="small">Also touches <b>{ATTR[q.touches].name}</b></span></div>}
      {done && <div className="banner good">{q.outcome === "partial" ? "Partly done" : q.outcome === "not_cleared" ? "Recorded" : "Cleared"}. +{q.xp_awarded + (q.xp_correction?.amount ?? 0)} XP</div>}
      {q.xp_correction && <div className="banner">{q.xp_correction.reason}: {q.xp_correction.amount} XP, kept in your ledger.</div>}
      {err && <p className="err" role="alert">{err}</p>}
      {active && <div className="row">{elsewhere ? <>
        <button type="button" className="btn primary lg" onClick={today}>Do it today</button>
        <button type="button" className="btn" onClick={() => setView({ k: "when", q })}>{q.in_library ? "Pick a day" : "Move it"}</button>
      </> : <>
        <button type="button" className="btn primary lg" onClick={() => flow.start(q)}>{q.status === "paused" ? "Resume" : "Start quest"}</button>
        <button type="button" className="btn" onClick={() => setView({ k: "debrief", q, minutes: Math.round(elapsedSeconds(q) / 60) || q.estimated_minutes })}>Already done it</button>
        {!first && <button type="button" className="btn ghost" disabled={act.isPending} onClick={notToday}>Not today</button>}
      </>}</div>}
      {q.status === "skipped" && <div><button type="button" className="btn" onClick={() => setView({ k: "when", q })}>Bring it back</button></div>}
      {active && !first && <details className="personal quiet"><summary>Why this quest?</summary><p className="small dim" style={{ margin: 0 }}>
        {q.shaped ? q.shaped.why : q.source === "user" ? "You added this one yourself." : lane ? `You set ${lane.name} to ${STRENGTH[lane.priority].name}, so it gets about ${lane.weekly_target_minutes} minutes of your week.` : ""}</p></details>}
      {active && !first && <details className="personal quiet"><summary>More</summary>
        <div className="row"><button type="button" className="btn sm" onClick={() => flow.edit(q)}>Edit</button><button type="button" className="btn sm" onClick={() => setView({ k: "cancel", q })}>Remove</button>
          {["work", "money", "body"].includes(q.attribute) && <Link className="btn sm" to={`/practice?quest_id=${q.id}`} onClick={close}>Five-question challenge</Link>}</div>
        {q.attribute === "work" && <QuestStartPlan key={q.id} questId={q.id} />}
      </details>}
    </Sheet>
  );
}

/* ------------------------------------------------------------------ focus run */

function Focus({ q, setView, close }: { q: Quest; setView: (v: View) => void; close: () => void }) {
  const box = useRef<HTMLDivElement>(null);
  useDialog(box);
  const act = useQuestAction();
  const [quest, setQuest] = useState(q);
  const [now, setNow] = useState(Date.now());
  const [support, setSupport] = useState<QuestSupport | null>(null);
  const [helpPending, setHelpPending] = useState(false);
  const [budget, setBudget] = useState(Math.min(240, q.estimated_minutes));
  const [budgetExplicit, setBudgetExplicit] = useState(false);
  const entryKey = useRef(newKey());
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t); }, []);
  const secs = elapsedSeconds(quest, now);
  const target = quest.estimated_minutes * 60;
  const running = quest.status === "in_progress";
  const toggle = async () => {
    try { setQuest(await act.mutateAsync({ id: quest.id, action: running ? "pause" : "start" })); setErr(null); }
    catch (e) { setErr(issues(e)); }
  };
  const finish = () => setView({ k: "debrief", q: quest, minutes: Math.max(1, Math.round(secs / 60)) });
  useEffect(() => {
    if (document.visibilityState === "hidden") return;
    let live = true;
    api<QuestSupport>(`/quests/${q.id}/support`, { method: "POST", idempotencyKey: entryKey.current,
      body: { trigger: "entry", available_minutes: Math.min(240, q.estimated_minutes), budget_source: "quest_estimate" },
    }).then((s) => { if (live && !["continue", "none"].includes(s.action)) setSupport(s); }).catch(() => undefined);
    return () => { live = false; };
  }, [q.id, q.estimated_minutes]);
  const askSupport = async (trigger: "entry" | "stuck" | "smaller") => {
    setHelpPending(true); setErr(null);
    try { setSupport(await api<QuestSupport>(`/quests/${quest.id}/support`, {
      method: "POST", body: { trigger, available_minutes: budget, budget_source: budgetExplicit ? "user_input" : "quest_estimate" }, idempotencyKey: newKey(),
    })); } catch (e) { setErr(issues(e)); }
    finally { setHelpPending(false); }
  };
  return (
    <div className="focus" ref={box} tabIndex={-1} role="dialog" aria-modal="true" aria-label={`Focus: ${quest.title}`} style={acStyle(quest.attribute)}>
      <div className="mono tiny" style={{ color: "var(--accent)", letterSpacing: ".2em" }}>{running ? "QUEST IN PROGRESS" : "PAUSED"}</div>
      <h2 className="h2" style={{ maxWidth: 640 }}>{quest.title}</h2>
      <section className="quest-instructions" aria-label="Quest instructions">
        {quest.description && <p style={{ whiteSpace: "pre-wrap", marginTop: 0 }}>{quest.description}</p>}
        <b>Clear when</b>
        {quest.completion_criteria.length > 0
          ? <ul className="notes">{quest.completion_criteria.map((c, i) => <li key={i}>{c}</li>)}</ul>
          : <p>{quest.expected_outcome || quest.title}</p>}
      </section>
      <div className="timer" aria-live="off" role="timer" aria-label={`${Math.floor(secs / 60)} minutes elapsed`}>{clock(secs)}</div>
      <div className="ring" aria-hidden="true"><i style={{ width: `${Math.min(100, (secs / Math.max(1, target)) * 100)}%` }} /></div>
      <div className="small dim">{secs < target ? `About ${Math.ceil((target - secs) / 60)} min left, if you want them` : "Wrap up whenever you’re ready."}</div>
      {helpPending && <p role="status">Finding a fitting step…</p>}
      {support && <section className="quest-instructions banner" aria-label="Quest support" aria-live="polite">
        <b>{support.action === "none" ? "No extra step right now" : `${support.action === "small_step" ? "A smaller step" : "A little help"} · ${support.minutes} min`}</b>
        {support.action === "none" && <p>{support.reason === "saved_routine_required" ? "Follow your own routine for this one. Ascend won’t make up movements for you." : "That’s a short window. Pausing or finishing here is fine."}</p>}
        <ol className="notes">{support.steps.map((t, i) => <li key={i}>{t}</li>)}</ol>
        {support.completion_check && <p className="tiny dim">Full quest: {support.completion_check}</p>}
        <button type="button" className="btn sm" onClick={finish}>End here</button>
      </section>}
      {err && <p className="err" role="alert">{err}</p>}
      <div className="row focus-actions" style={{ justifyContent: "center" }}>
        <button type="button" className="btn primary lg" onClick={finish}>Finish</button>
        <button type="button" className="btn" onClick={toggle} disabled={act.isPending}>{running ? "Pause" : "Resume"}</button>
        <button type="button" className="btn ghost" onClick={() => askSupport("smaller")} disabled={helpPending}>Make it smaller</button>
        <button type="button" className="btn ghost" onClick={close}>Minimise</button>
      </div>
      <details className="quest-instructions">
        <summary>More help</summary>
        <div className="row" style={{ marginTop: 10 }}><button type="button" className="btn sm" onClick={() => askSupport("stuck")} disabled={helpPending}>Show me an example</button></div>
        <div className="field" style={{ marginTop: 12 }}><label htmlFor="support-budget">Minutes you have now</label>
          <div className="row"><input id="support-budget" type="number" min={0} max={240} value={budget} style={{ width: 110 }} onChange={(e) => { setBudget(Math.max(0, Math.min(240, Number(e.target.value)))); setBudgetExplicit(true); }} />
            <button type="button" className="btn sm" disabled={helpPending} onClick={() => askSupport("entry")}>Fit it to this time</button></div></div>
      </details>
    </div>
  );
}

/* ------------------------------------------------------------------ debrief */

function Debrief({ q, minutes, onDone, close }: { q: Quest; minutes: number; onDone: (r: ProgressResult) => void; close: () => void }) {
  const complete = useComplete();
  const key = useRef(newKey());   // one key per debrief, so a double-submit or retry can't award twice
  const [outcome, setOutcome] = useState<"cleared" | "partial">("cleared");
  const [actual, setActual] = useState(minutes);
  const [feel, setFeel] = useState<"too_easy" | "right" | "too_hard">("right");
  const [feelExplicit, setFeelExplicit] = useState(false);
  const [engagement, setEngagement] = useState<number | null>(null);
  const [help, setHelp] = useState<"none" | "hint" | "solution">("none");
  const [learning, setLearning] = useState("");
  const [note, setNote] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const submit = async () => {
    prepareQuestSound();
    try {
      const r = await complete.mutateAsync({ id: q.id, key: key.current, body: {
        outcome, actual_minutes: actual, feel, engagement: engagement ?? 3, help, feel_explicit: feelExplicit, engagement_explicit: engagement !== null,
        blockers: [], learning: learning.trim() || null, reflection: note.trim() || null } });
      trackQuest("quest.outcome_recorded", "quest_debrief", q.id, { lane: q.attribute, outcome: r.quest.outcome ?? "cleared" });
      if (r.quest.outcome === "cleared" && r.xp.amount > 0 && !r.safety?.help_card) playQuestSound(r.quest.id);
      onDone(r);
    } catch (e) { setErr(issues(e)); }
  };
  return (
    <Sheet title="Debrief" attr={q.attribute} onClose={close} label={`Debrief: ${q.title}`}>
      <div><div className="h2">{q.title}</div><QuestMeta q={q} /></div>
      <div className="field"><span className="label">How did it go?</span>
        <div className="choice">{([["cleared", "Cleared", "Did what it asked"], ["partial", "Partly", "Real progress"]] as const).map(([v, l, s]) =>
          <button key={v} type="button" className="opt" aria-pressed={outcome === v} onClick={() => setOutcome(v)}>{l}<small>{s}</small></button>)}</div></div>
      <div className="field"><span className="label">How did it feel?</span>
        <Seg full label="How it felt" value={feel} onChange={(v) => { setFeel(v); setFeelExplicit(true); }} options={[{ value: "too_easy", label: "Easy" }, { value: "right", label: "About right" }, { value: "too_hard", label: "Hard" }]} /></div>
      <div className="field"><label htmlFor="fnote">A moment worth keeping? Optional</label>
        <textarea id="fnote" value={note} maxLength={300} style={{ minHeight: 60 }} placeholder="In your own words" onChange={(e) => setNote(e.target.value)} />
        <span className="tiny dim">Only you see this. Ascend may bring it back one day.</span></div>
      <details className="personal quiet"><summary>Add more detail</summary>
        <div className="stack" style={{ paddingTop: 6 }}>
          <div className="field"><label htmlFor="dm">Minutes spent</label><input id="dm" type="number" min={0} max={720} value={actual} style={{ maxWidth: 160 }} onChange={(e) => setActual(Math.max(0, Number(e.target.value)))} /></div>
          <div className="field"><span className="label">Help used</span>
            <Seg label="Help used" value={help} onChange={setHelp} options={[{ value: "none", label: "None" }, { value: "hint", label: "A hint" }, { value: "solution", label: "Looked at a solution" }]} /></div>
          <div className="field"><span className="label">How much did you enjoy it?</span>
            <Seg label="Enjoyment, 1 to 5" value={engagement} onChange={setEngagement} options={[1, 2, 3, 4, 5].map((n) => ({ value: n, label: String(n) }))} /></div>
          <div className="field"><label htmlFor="dl">What did you learn?</label><textarea id="dl" value={learning} maxLength={2000} style={{ minHeight: 60 }} onChange={(e) => setLearning(e.target.value)} /></div>
        </div></details>
      {err && <p className="err" role="alert">{err}</p>}
      <div className="row"><button type="button" className="btn primary lg" onClick={submit} disabled={complete.isPending}>{complete.isPending ? "Recording…" : "Record result"}</button>
        <button type="button" className="btn ghost" onClick={close}>Not yet</button></div>
    </Sheet>
  );
}

/* ------------------------------------------------------------------ reward */

const BONUS_LABEL: Record<string, string> = { first_clear: "First real mission", daily_clear: "Today’s quests, all clear", milestone: "Milestone reached", goal: "Main quest complete", skill_advance: "Skill advanced" };

function Reward({ r, onNext }: { r: ProgressResult; onNext: () => void }) {
  const box = useRef<HTMLDivElement>(null);
  useDialog(box);
  const q = r.quest, p = r.progress.player;
  const total = r.xp.amount + r.bonuses.reduce((a, b) => a + b.amount, 0);
  const notes = [
    ...r.skill_changes.filter(isAwakening).map((c) => `${c.skill} woke up: ${c.from} → ${c.to}`),
    ...Object.entries(r.progress.attributes).filter(([, v]) => v.level.after > v.level.before).map(([k, v]) => `${ATTR[k as AttrKey]?.name ?? k} level ${v.level.before} → ${v.level.after}`),
    ...(p.level.after > p.level.before ? [`Player level ${p.level.before} → ${p.level.after}`] : []),
    ...(p.rank.after !== p.rank.before ? [`Rank ${p.rank.before} → ${p.rank.after}`] : []),
  ];
  useEffect(() => { trackQuest("reward.receipt_viewed", "quest_reward", q.id, { lane: q.attribute }); }, [q.id, q.attribute]);
  return (
    <div className="scrim">
      <div className="sheet win narrow" role="dialog" aria-modal="true" aria-label="Quest result" style={acStyle(q.attribute)} tabIndex={-1} ref={box}>
        <div className="winbody stack stagger reward" style={{ padding: "24px 18px" }}>
          <h2 className="mono small" style={{ color: "var(--accent)", margin: 0, fontWeight: 400 }}>[System] {q.outcome === "partial" ? "Partial clear recorded." : "Quest cleared."}</h2>
          <div><div className="xp">+{total} XP</div><div className="dim small">{q.title}</div></div>
          <div>
            <div className="xpline"><span>{ATTR[q.attribute].name}{q.skill_name ? ` · ${q.skill_name}` : ""}</span><b>+{r.xp.amount}</b></div>
            {r.bonuses.map((b) => <div className="xpline" key={b.kind}><span>{BONUS_LABEL[b.kind] ?? cap(b.kind)}</span><b>+{b.amount}</b></div>)}
          </div>
          {r.touched && <div className="touch" style={acStyle(r.touched)}><Glyph k={r.touched} size={24} />
            <span className="small"><b>{ATTR[r.touched].name}</b> was touched too.<br /><span className="dim">It shows in your week. The XP stays in {ATTR[q.attribute].name}.</span></span></div>}
          {notes.length > 0 && <ul className="notes" style={{ textAlign: "left", margin: 0 }}>{notes.map((n) => <li key={n}>{n}</li>)}</ul>}
          {r.whisper && <p className="whisper">{r.whisper}</p>}
          <div className="row" style={{ justifyContent: "center" }}><button type="button" className="btn primary lg" onClick={onNext}>Continue</button></div>
          <details className="personal quiet" style={{ textAlign: "left" }}><summary>How this was counted</summary>
            {r.xp.lines.map(([k, v]) => <div className="xpline" key={k}><span>{k}</span><b>{v}</b></div>)}
            {r.adaptations.map((a) => <p key={a.code} className="small dim">{a.message}</p>)}
          </details>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ cinematics */

function Cine({ label, color, children }: { label: string; color?: AttrKey; children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  useDialog(box);
  return <div className="cine" ref={box} tabIndex={-1} role="dialog" aria-modal="true" aria-label={label} style={color ? acStyle(color) : { ["--ac" as string]: "var(--char)" }}>
    <div className="rings" aria-hidden="true"><i /><i /><i /></div><div className="inner">{children}</div></div>;
}

function TitleCine({ t, last, onNext }: { t: Title; last: boolean; onNext: () => void }) {
  const s = useStatus();
  return (
    <Cine label="New title">
      <div className="appear"><Emblem size={150} stage={Math.max(1, s.data?.emblem.stage ?? 1)} /></div>
      <div className="kicker appear d1" style={{ color: "var(--char)", letterSpacing: ".14em" }}>THE SYSTEM GIVES YOU A TITLE</div>
      <h2 className="big appear d2" style={{ margin: 0, textShadow: "0 0 40px rgba(160,130,255,.8)" }}>{t.title}</h2>
      <p className="dim appear d3" style={{ margin: 0 }}>{t.description} Yours for good.</p>
      <div className="appear d3"><button type="button" className="btn primary lg" onClick={onNext}>{last && t.code === "first_quest" ? "Enter Ascend" : "Continue"}</button></div>
    </Cine>
  );
}

function Advanced({ c, onNext }: { c: ProgressResult["skill_changes"][number]; onNext: () => void }) {
  return (
    <Cine label="Skill advanced" color={c.attribute}>
      <div className="abig appear" style={{ width: 84, height: 84, margin: 18 }}><Glyph k={c.attribute} size={42} /></div>
      <div className="kicker appear d1" style={{ letterSpacing: ".14em" }}>SKILL ADVANCED</div>
      <h2 className="big appear d2" style={{ margin: 0 }}>{c.skill}</h2>
      <div className="trans appear d3"><span className="dim">{c.from}</span><span aria-hidden="true">→</span><span className="to">{c.to}</span></div>
      <p className="dim appear d3" style={{ margin: 0 }}>Earned on evidence, not XP.</p>
      <div className="appear d3"><button type="button" className="btn primary lg" onClick={onNext}>Continue</button></div>
    </Cine>
  );
}

/* ------------------------------------------------------------------ remove */

function Cancel({ q, close }: { q: Quest; close: () => void }) {
  const act = useQuestAction();
  const toast = useToast();
  const [err, setErr] = useState<string | null>(null);
  const go = async () => {
    try { await act.mutateAsync({ id: q.id, action: "cancel", body: { reason: null } }); toast("Removed."); close(); }
    catch (e) { setErr(issues(e)); }
  };
  return (
    <Sheet title="Remove quest" attr={q.attribute} onClose={close} label={`Remove ${q.title}`}>
      <p className="small" style={{ margin: 0 }}>Remove “{q.title}” for good? Anything you’ve earned stays.</p>
      {err && <p className="err" role="alert">{err}</p>}
      <div className="row"><button type="button" className="btn danger" disabled={act.isPending} onClick={go}>Remove it</button>
        <button type="button" className="btn ghost" onClick={close}>Keep it</button></div>
    </Sheet>
  );
}

/* ------------------------------------------------------------------ editor */

function QuestEditor({ q, defaults, close }: { q: Quest | null; defaults: QuestDefaults; close: () => void }) {
  const toast = useToast();
  const refresh = useRefreshAll();
  const [attribute, setAttribute] = useState<AttrKey>(q?.attribute ?? defaults.attribute ?? "work");
  const detail = useAttribute(attribute);
  const goals = useGoals();
  const [f, setF] = useState({
    title: q?.title ?? defaults.title ?? "", kind: q?.kind ?? defaults.kind ?? "daily", skill_id: q?.skill_id ?? defaults.skill_id ?? "",
    goal_id: q?.goal_id ?? defaults.goal_id ?? "", milestone_id: q?.milestone_id ?? defaults.milestone_id ?? "",
    difficulty: q?.difficulty ?? 2, estimated_minutes: q?.estimated_minutes ?? 30, minimum_minutes: q?.minimum_minutes ?? 10,
    priority: q?.priority ?? "medium", description: q?.description ?? "", expected_outcome: q?.expected_outcome ?? "",
    criteria: (q?.completion_criteria ?? []).join("\n"), deadline: q?.deadline ?? "", host_category: q?.host_category ?? "",
    touches: q?.touches ?? "", is_trial: q?.is_trial ?? false,
  });
  const w = useWhen();
  const nav = useNavigate();
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = <K extends keyof typeof f>(k: K, v: (typeof f)[K]) => setF((x) => ({ ...x, [k]: v }));
  const flat = (detail.data?.skills ?? []).flatMap((s) => [s, ...(s.children ?? [])]).filter((s) => !s.archived && !s.pattern_only);
  const skills = flat;
  const attrGoals = (goals.data ?? []).filter((g) => g.attribute === attribute && ["active", "draft"].includes(g.status));
  const goal = attrGoals.find((g) => g.id === f.goal_id);
  const hostable = ({ body: "exercise", relationships: "relationship", mind: "leisure", learning: "leisure" } as Partial<Record<AttrKey, string>>)[attribute] ?? null;

  const save = async () => {
    setBusy(true); setErr(null);
    const body: Record<string, unknown> = {
      title: f.title.trim(), kind: f.kind, skill_id: f.skill_id || null, goal_id: f.goal_id || null, milestone_id: f.milestone_id || null,
      difficulty: f.difficulty, estimated_minutes: f.estimated_minutes, minimum_minutes: Math.min(f.minimum_minutes, f.estimated_minutes),
      priority: f.priority, description: f.description.trim() || null, expected_outcome: f.expected_outcome.trim() || null,
      completion_criteria: f.criteria.split("\n").map((s) => s.trim()).filter(Boolean), host_category: f.host_category || null,
      touches: f.touches && f.touches !== attribute ? f.touches : null,
    };
    try {
      if (q) {
        if (f.deadline) body.deadline = f.deadline; else body.clear_deadline = true;
        await api(`/quests/${q.id}`, { method: "PATCH", body, ifMatch: q.version });
        toast("Quest updated.");
      } else {
        Object.assign(body, { attribute, is_trial: f.kind === "challenge" && f.is_trial, deadline: f.deadline || null, ...whenBody(w.when, w.day) });
        await api("/quests", { method: "POST", body, idempotencyKey: newKey() });
        toast(whenDone(w.when, w.day));
        nav(whenPage(w.when));
      }
      refresh();
      close();
    } catch (e) {
      setErr(e instanceof ApiError && e.status === 409 && e.code === "version_conflict" ? "This quest changed elsewhere. Close and reopen it to see the latest." : issues(e));
      setBusy(false);
    }
  };
  return (
    <Sheet title={q ? "Edit quest" : "New quest"} attr={attribute} onClose={close}>
      <div className="field"><label htmlFor="qt">Title</label>
        <input id="qt" type="text" value={f.title} maxLength={160} onChange={(e) => set("title", e.target.value)} placeholder="e.g. Solve two graph problems" autoFocus /></div>
      <div className="grid3">
        <div className="field"><label htmlFor="qa">Lane</label>
          <select id="qa" value={attribute} disabled={!!q} onChange={(e) => { setAttribute(e.target.value as AttrKey); setF((x) => ({ ...x, skill_id: "", goal_id: "", milestone_id: "", host_category: "" })); }}>
            {ATTR_ORDER.map((k) => <option key={k} value={k}>{ATTR[k].name}</option>)}</select></div>
        <div className="field"><label htmlFor="qs">Skill it builds</label>
          <select id="qs" value={f.skill_id} onChange={(e) => set("skill_id", e.target.value)}>
            <option value="">No skill, just the lane</option>
            {skills.map((s) => <option key={s.id} value={s.id}>{s.parent_id ? "  ↳ " : ""}{s.name}</option>)}</select></div>
        <div className="field"><label htmlFor="qk">Type</label>
          <select id="qk" value={f.kind} onChange={(e) => set("kind", e.target.value as Quest["kind"])}>
            {["daily", "main", "side", "challenge", "exploration"].map((k) => <option key={k} value={k}>{KIND_LABEL[k]}</option>)}</select></div>
      </div>
      <div className="grid3">
        <div className="field"><label htmlFor="qg">Main quest (goal)</label>
          <select id="qg" value={f.goal_id} onChange={(e) => setF((x) => ({ ...x, goal_id: e.target.value, milestone_id: "" }))}>
            <option value="">None</option>{attrGoals.map((g) => <option key={g.id} value={g.id}>{g.title}</option>)}</select></div>
        <div className="field"><label htmlFor="qm">Milestone</label>
          <select id="qm" value={f.milestone_id} disabled={!goal} onChange={(e) => set("milestone_id", e.target.value)}>
            <option value="">None</option>{goal?.milestones.filter((m) => !m.done_at).map((m) => <option key={m.id} value={m.id}>{m.title}</option>)}</select></div>
        <div className="field"><label htmlFor="qp">Priority</label>
          <select id="qp" value={f.priority} onChange={(e) => set("priority", e.target.value)}>
            {["low", "medium", "high", "critical"].map((p) => <option key={p} value={p}>{cap(p)}</option>)}</select></div>
      </div>
      <div className="field"><span className="label">Difficulty</span>
        <Seg label="Difficulty" value={f.difficulty} onChange={(v) => set("difficulty", v)} options={[[1, "1 Easy"], [2, "2"], [3, "3 Stretch"], [4, "4"], [5, "5 Hard"]].map(([v, l]) => ({ value: v as number, label: l as string }))} /></div>
      <div className="grid3">
        <div className="field"><label htmlFor="qe">Estimated minutes</label><input id="qe" type="number" min={1} max={720} value={f.estimated_minutes} onChange={(e) => set("estimated_minutes", Number(e.target.value))} /></div>
        <div className="field"><label htmlFor="qmin">Minimum version (minutes)</label><input id="qmin" type="number" min={1} max={720} value={f.minimum_minutes} onChange={(e) => set("minimum_minutes", Number(e.target.value))} /></div>
        <div className="field"><label htmlFor="qd">Deadline (optional)</label><input id="qd" type="date" value={f.deadline} onChange={(e) => set("deadline", e.target.value)} /></div>
      </div>
      <div className="field"><label htmlFor="qtc">Also touches (optional)</label>
        <select id="qtc" value={f.touches} onChange={(e) => set("touches", e.target.value as AttrKey | "")}><option value="">Only this lane</option>{ATTR_ORDER.filter((k) => k !== attribute).map((k) => <option key={k} value={k}>{ATTR[k].name}</option>)}</select>
        <span className="hint">A second lane this quest helps. It shows in your week and earns no XP there.</span></div>
      {!q && <WhenPicker when={w.when} day={w.day} minutes={f.estimated_minutes} onWhen={w.setWhen} onDay={w.setDay} />}
      {hostable && <label className="row small"><input type="checkbox" checked={f.host_category === hostable} onChange={(e) => set("host_category", e.target.checked ? hostable : "")} />
        Do this during my {hostable} time</label>}
      {f.kind === "challenge" && !q && <label className="row small"><input type="checkbox" checked={f.is_trial} onChange={(e) => set("is_trial", e.target.checked)} />
        This is a trial: a test of the skill on your own, used for rank-ups</label>}
      <div className="field"><label htmlFor="qo">Clear when… (expected outcome)</label><input id="qo" type="text" value={f.expected_outcome} maxLength={1000} onChange={(e) => set("expected_outcome", e.target.value)} /></div>
      <div className="field"><label htmlFor="qc">Checklist, one per line (optional)</label><textarea id="qc" value={f.criteria} style={{ minHeight: 60 }} onChange={(e) => set("criteria", e.target.value)} /></div>
      <div className="field"><label htmlFor="qn">Notes (optional)</label><textarea id="qn" value={f.description} maxLength={4000} style={{ minHeight: 60 }} onChange={(e) => set("description", e.target.value)} /></div>
      {err && <p className="err" role="alert">{err}</p>}
      <div className="row"><button type="button" className="btn primary" disabled={busy || !f.title.trim() || f.estimated_minutes < 1} onClick={save}>{q ? "Save changes" : whenButton(w.when, w.day)}</button>
        <button type="button" className="btn ghost" onClick={close}>Cancel</button></div>
    </Sheet>
  );
}
