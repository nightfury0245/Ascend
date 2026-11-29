/* The quest flow: brief → focus run → debrief → reward → cinematics.
   Every overlay in the app that acts on a single quest lives here so the rules stay in one place. */
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ApiError, api, issues, newKey } from "../api/client";
import { trackQuest } from "../api/track";
import { playQuestSound, prepareQuestSound } from "../components/questSound";
import { QuestStartPlan } from "../components/QuestStartPlan";
import { Link } from "react-router-dom";
import { useAttribute, useComplete, useGoals, useQuestAction, useRefreshAll } from "../api/hooks";
import type { AttrKey, ProgressResult, Quest, QuestSupport } from "../api/types";
import { ATTR_ORDER } from "../api/types";
import { ATTR, Glyph, Seg, acStyle, cap, fmtDate, todayLocal, useToast } from "../components/ui";

export type QuestDefaults = Partial<Pick<Quest, "attribute" | "goal_id" | "milestone_id" | "skill_id" | "kind" | "title">> & { scheduled_date?: string | null };

type View =
  | { k: "brief"; q: Quest }
  | { k: "focus"; q: Quest }
  | { k: "debrief"; q: Quest; minutes: number; stuck?: boolean }
  | { k: "reward"; r: ProgressResult }
  | { k: "skip"; q: Quest }
  | { k: "resched"; q: Quest }
  | { k: "cancel"; q: Quest }
  | { k: "edit"; q: Quest | null; defaults: QuestDefaults };

interface Flow { open: (q: Quest) => void; focus: (q: Quest) => void; create: (d?: QuestDefaults) => void; edit: (q: Quest) => void }
const Ctx = createContext<Flow>({ open: () => {}, focus: () => {}, create: () => {}, edit: () => {} });
export const useQuestFlow = () => useContext(Ctx);

const KIND_LABEL: Record<string, string> = { main: "Main quest", daily: "Daily quest", side: "Side quest", challenge: "Challenge", exploration: "Exploration" };
export const kindLabel = (q: Quest) => (q.is_trial ? "Trial" : KIND_LABEL[q.kind] ?? q.kind);
const ACTIVE = ["planned", "in_progress", "paused"];
const isAwakening = (c: { from: string }) => c.from.toLowerCase() === "undiscovered";

export function elapsedSeconds(q: Quest, now = Date.now()): number {
  const live = q.status === "in_progress" && q.resumed_at ? Math.max(0, (now - new Date(q.resumed_at).getTime()) / 1000) : 0;
  return Math.floor(q.active_seconds + live);
}

export function QuestFlowProvider({ children }: { children: ReactNode }) {
  const [view, setView] = useState<View | null>(null);
  const refresh = useRefreshAll();
  const finishTutorial = (r: ProgressResult) => {
    if (r.activation_mission) void api("/activation/finish", { method: "POST" }).then(() => refresh()).catch(() => undefined);
  };
  const flow = useMemo<Flow>(() => ({
    open: (q) => setView(q.status === "in_progress" ? { k: "focus", q } : { k: "brief", q }),
    focus: (q) => setView({ k: "focus", q }),
    create: (d = {}) => setView({ k: "edit", q: null, defaults: d }),
    edit: (q) => setView({ k: "edit", q, defaults: {} }),
  }), []);
  const close = useCallback(() => setView(null), []);

  useEffect(() => {
    if (!view || view.k === "focus") return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [view, close]);

  let overlay: ReactNode = null;
  if (view?.k === "brief") overlay = <Brief q={view.q} setView={setView} close={close} />;
  if (view?.k === "focus") overlay = <Focus q={view.q} setView={setView} close={close} />;
  if (view?.k === "debrief") overlay = <Debrief q={view.q} minutes={view.minutes} stuck={view.stuck} onDone={(r) => setView({ k: "reward", r })} close={close} />;
  if (view?.k === "reward") overlay = <Reward r={view.r} onNext={() => { finishTutorial(view.r); close(); }}
    onQuest={(q) => { finishTutorial(view.r); setView({ k: "brief", q }); }} />;
  if (view?.k === "skip") overlay = <Skip q={view.q} close={close} />;
  if (view?.k === "resched") overlay = <Reschedule q={view.q} close={close} />;
  if (view?.k === "cancel") overlay = <Cancel q={view.q} close={close} />;
  if (view?.k === "edit") overlay = <QuestEditor q={view.q} defaults={view.defaults} close={close} />;

  return <Ctx.Provider value={flow}>{children}{overlay}</Ctx.Provider>;
}

/* ------------------------------------------------------------------ shared bits */

function Sheet({ title, attr, onClose, children, label }: { title: string; attr?: AttrKey | null; onClose: () => void; children: ReactNode; label?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { ref.current?.focus(); }, []);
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
      <span>Difficulty {q.difficulty}</span>
      {q.goal_title && <span>{q.goal_title}</span>}
      {q.host_category && <span className="slot">In your {q.host_category === "exercise" ? "exercise" : "relationship"} time</span>}
      {q.reschedule_count > 0 && <span>Moved {q.reschedule_count}×</span>}
    </div>
  );
}

const pad = (n: number) => String(n).padStart(2, "0");
const clock = (s: number) => `${pad(Math.floor(s / 60))}:${pad(s % 60)}`;

/* ------------------------------------------------------------------ brief */

function Brief({ q, setView, close }: { q: Quest; setView: (v: View) => void; close: () => void }) {
  const act = useQuestAction();
  const [err, setErr] = useState<string | null>(null);
  const flow = useQuestFlow();
  const active = ACTIVE.includes(q.status);
  useEffect(() => { trackQuest("quest.opened", "quest_brief", q.id, { lane: q.attribute }); }, [q.id, q.attribute]);
  const start = async () => {
    try {
      const nq = await act.mutateAsync({ id: q.id, action: "start" });
      trackQuest("quest.started", "quest_brief", q.id, { lane: q.attribute });
      setView({ k: "focus", q: nq });
    }
    catch (e) { setErr(issues(e)); }
  };
  return (
    <Sheet title={kindLabel(q)} attr={q.attribute} onClose={close} label={q.title}>
      <div className="row" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
        <Glyph k={q.attribute} size={26} />
        <div><h3 className="h2">{q.title}</h3><QuestMeta q={q} /></div>
      </div>
      {q.description && <p className="small" style={{ margin: 0, whiteSpace: "pre-wrap" }}>{q.description}</p>}
      {q.expected_outcome && <div className="banner" style={acStyle(q.attribute)}><span className="tiny dim">Clear when</span><br />{q.expected_outcome}</div>}
      {q.completion_criteria.length > 0 && <ul className="notes">{q.completion_criteria.map((c, i) => <li key={i}>{c}</li>)}</ul>}
      {q.minimum_minutes < q.estimated_minutes && active && <p className="tiny dim" style={{ margin: 0 }}>Short on time? Use Make it smaller during the quest, then record only the criteria you actually meet.</p>}
      {q.status === "done" && (q.outcome === "not_cleared"
        ? <div className="banner">Not cleared, recorded honestly. No XP.</div>
        : <div className="banner good">Cleared{q.outcome && q.outcome !== "cleared" ? ` (${cap(q.outcome)})` : ""}. +{q.xp_awarded + (q.xp_correction?.amount ?? 0)} XP</div>)}
      {q.xp_correction && <div className="banner warn">{q.xp_correction.reason}: {q.xp_correction.amount} XP, kept in your ledger.</div>}
      {q.status === "skipped" && <div className="banner warn">Skipped: {q.skip_reason}</div>}
      {err && <p className="err" role="alert">{err}</p>}
      {active && (
        <div className="row">
          <button type="button" className="btn primary lg" onClick={start} disabled={act.isPending}>{q.status === "paused" ? "Resume" : "Start quest"}</button>
          <button type="button" className="btn" onClick={() => setView({ k: "debrief", q, minutes: Math.round(elapsedSeconds(q) / 60) || q.estimated_minutes })}>Already done it</button>
          <span className="spacer" />
          <button type="button" className="btn ghost sm" onClick={() => setView({ k: "skip", q })}>Skip</button>
          <button type="button" className="btn ghost sm" onClick={() => setView({ k: "resched", q })}>Move</button>
          <button type="button" className="btn ghost sm" onClick={() => flow.edit(q)}>Edit</button>
          <button type="button" className="btn ghost sm" onClick={() => setView({ k: "cancel", q })}>Cancel quest</button>
        </div>
      )}
      {q.status === "skipped" && <div className="row"><button type="button" className="btn sm" onClick={() => setView({ k: "resched", q })}>Bring it back</button></div>}
      {active && q.attribute === "career" && <QuestStartPlan key={q.id} questId={q.id} />}
      {active && ["career", "money", "workout"].includes(q.attribute) && <Link className="btn" to={`/practice?quest_id=${q.id}`} onClick={close}>Try a five-question challenge</Link>}
    </Sheet>
  );
}

/* ------------------------------------------------------------------ focus run */

function Focus({ q, setView, close }: { q: Quest; setView: (v: View) => void; close: () => void }) {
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
  const finish = (isStuck = false) => setView({ k: "debrief", q: quest, minutes: Math.max(1, Math.round(secs / 60)), stuck: isStuck });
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
    <div className="focus" role="dialog" aria-modal="true" aria-label={`Focus: ${quest.title}`} style={acStyle(quest.attribute)}>
      <div className="mono tiny" style={{ color: "var(--accent)", letterSpacing: ".2em" }}>{running ? "QUEST IN PROGRESS" : "PAUSED"}</div>
      <h1 className="h2" style={{ maxWidth: 640 }}>{quest.title}</h1>
      <section className="quest-instructions" aria-label="Quest instructions">
        {quest.description && <p style={{ whiteSpace: "pre-wrap", marginTop: 0 }}>{quest.description}</p>}
        <b>Clear when</b>
        {quest.completion_criteria.length > 0
          ? <ul className="notes">{quest.completion_criteria.map((c, i) => <li key={i}>{c}</li>)}</ul>
          : <p>{quest.expected_outcome || quest.title}</p>}
      </section>
      <div className="timer" aria-live="off" role="timer" aria-label={`${Math.floor(secs / 60)} minutes elapsed`}>{clock(secs)}</div>
      <div className="ring" aria-hidden="true"><i style={{ width: `${Math.min(100, (secs / Math.max(1, target)) * 100)}%` }} /></div>
      <div className="small dim">{secs < target ? `About ${Math.ceil((target - secs) / 60)} min to the estimate` : "Past the estimate. Wrap up when you're ready."}</div>
      <details className="quest-instructions">
        <summary>Adjust support to my time</summary>
        <label htmlFor="support-budget">Minutes available now</label>
        <input id="support-budget" type="number" min={0} max={240} value={budget} onChange={(e) => { setBudget(Math.max(0, Math.min(240, Number(e.target.value)))); setBudgetExplicit(true); }} />
        <button className="btn sm" disabled={helpPending} onClick={() => askSupport("entry")}>Fit support to this time</button>
      </details>
      {helpPending && <p role="status">Finding a fitting step…</p>}
      {support && <section className="quest-instructions banner" aria-label="Quest support" aria-live="polite">
        <b>{support.action === "none" ? "No extra step right now" : `${support.action === "small_step" ? "A smaller support step" : "Support for this quest"} · ${support.minutes} min`}</b>
        {!budgetExplicit && <p className="tiny dim">Using the quest's estimated time. Adjust support above if your available time has changed.</p>}
        {support.action === "none" && <p>{support.reason === "saved_routine_required" ? "Use your existing workout instructions. Support won't invent a new routine or change its intensity." : "No fitting step in this time. You can pause or finish for today."}</p>}
        <ol className="notes">{support.steps.map((t, i) => <li key={i}>{t}</li>)}</ol>
        {support.completion_check && <p className="tiny dim">Full quest: {support.completion_check}</p>}
        <button type="button" className="btn sm" onClick={() => finish(true)}>End here and debrief</button>
      </section>}
      {err && <p className="err" role="alert">{err}</p>}
      <div className="row focus-actions" style={{ justifyContent: "center" }}>
        <button type="button" className="btn primary lg" onClick={() => finish(false)}>Finish</button>
        <button type="button" className="btn" onClick={toggle} disabled={act.isPending}>{running ? "Pause" : "Resume"}</button>
        <button type="button" className="btn ghost" onClick={() => askSupport("stuck")} disabled={helpPending}>I'm stuck</button>
        <button type="button" className="btn ghost" onClick={() => askSupport("smaller")} disabled={helpPending}>Make it smaller</button>
        <button type="button" className="btn ghost" onClick={close}>Minimise</button>
      </div>
      <p className="tiny faint" style={{ margin: 0 }}>Finish when the work is done. The timer is an estimate, not a reward requirement.</p>
    </div>
  );
}

/* ------------------------------------------------------------------ debrief */

const BLOCKERS: [string, string][] = [["too_difficult", "Too difficult"], ["not_enough_time", "Not enough time"], ["estimate_off", "Estimate was off"],
  ["low_energy", "Low energy"], ["interrupted", "Interrupted"], ["missing_prerequisite", "Missing a prerequisite"], ["lost_interest", "Lost interest"], ["external_event", "Something came up"]];

function Debrief({ q, minutes, stuck, onDone, close }: { q: Quest; minutes: number; stuck?: boolean; onDone: (r: ProgressResult) => void; close: () => void }) {
  const complete = useComplete();
  const key = useRef(newKey());   // one key per debrief, so a double-submit or retry can't award twice
  const [outcome, setOutcome] = useState<"cleared" | "partial" | "not_cleared">(stuck ? "partial" : "cleared");
  const [actual, setActual] = useState(minutes);
  const [feel, setFeel] = useState<"too_easy" | "right" | "too_hard">(stuck ? "too_hard" : "right");
  const [engagement, setEngagement] = useState(3);
  const [feelExplicit, setFeelExplicit] = useState(false);
  const [engagementExplicit, setEngagementExplicit] = useState(false);
  const [help, setHelp] = useState<"none" | "hint" | "solution">("none");
  const [blockers, setBlockers] = useState<string[]>([]);
  const [learning, setLearning] = useState("");
  const [reflection, setReflection] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const askBlockers = outcome !== "cleared" || feel === "too_hard";
  const quick = q.estimated_minutes <= 10;   // a micro-quest shouldn't cost more to report than to do
  const submit = async () => {
    prepareQuestSound();
    try {
      const r = await complete.mutateAsync({ id: q.id, key: key.current, body: {
        outcome, actual_minutes: actual, feel, engagement, help, feel_explicit: feelExplicit, engagement_explicit: engagementExplicit,
        blockers: askBlockers ? blockers : [], learning: learning.trim() || null, reflection: reflection.trim() || null } });
      trackQuest("quest.outcome_recorded", "quest_debrief", q.id, { lane: q.attribute, outcome: r.quest.outcome ?? "cleared" });
      if (r.quest.outcome === "cleared" && r.xp.amount > 0) playQuestSound(r.quest.id);
      onDone(r);
    } catch (e) { setErr(issues(e)); }
  };
  return (
    <Sheet title="Debrief" attr={q.attribute} onClose={close} label={`Debrief: ${q.title}`}>
      <div><div className="h2">{q.title}</div><QuestMeta q={q} /></div>
      <div className="field"><span className="label">How did it go?</span>
        <div className="choice">
          {([["cleared", "Cleared", "Did what it asked"], ["partial", "Partly", "Real progress, not all"], ["not_cleared", "Not cleared", "Recorded honestly, no XP"]] as const).map(([v, l, s]) =>
            <button key={v} type="button" className="opt" aria-pressed={outcome === v} onClick={() => setOutcome(v)}>{l}<small>{s}</small></button>)}
        </div></div>
      <div className="field"><label htmlFor="dm">Minutes actually spent</label>
        <input id="dm" type="number" min={0} max={720} value={actual} style={{ maxWidth: 160 }} onChange={(e) => setActual(Math.max(0, Number(e.target.value)))} />
        <span className="hint">Estimated {q.estimated_minutes}. This teaches the planner your real pace.</span></div>
      {askBlockers && <div className="field"><span className="label">What got in the way?</span>
        <div className="row">{BLOCKERS.map(([v, l]) => <button key={v} type="button" className="chip" aria-pressed={blockers.includes(v)}
          onClick={() => setBlockers((b) => b.includes(v) ? b.filter((x) => x !== v) : [...b, v])}>{l}</button>)}</div></div>}
      <details className="personal" open={!quick}>
        <summary>{quick ? "Add more detail (optional)" : "Details"}</summary>
      <div className="grid2" style={{ marginTop: 10 }}>
        <div className="field"><span className="label">Difficulty felt</span>
          <Seg label="Difficulty felt" value={feel} onChange={(v) => { setFeel(v); setFeelExplicit(true); }} options={[{ value: "too_easy", label: "Too easy" }, { value: "right", label: "About right" }, { value: "too_hard", label: "Too hard" }]} /></div>
        <div className="field"><span className="label">Help used</span>
          <Seg label="Help used" value={help} onChange={setHelp} options={[{ value: "none", label: "None" }, { value: "hint", label: "A hint" }, { value: "solution", label: "Looked at a solution" }]} /></div>
        <div className="field"><span className="label">How engaged were you?</span>
          <Seg label="Engagement" value={engagement} onChange={(v) => { setEngagement(v); setEngagementExplicit(true); }} options={[1, 2, 3, 4, 5].map((n) => ({ value: n, label: String(n) }))} /></div>
      </div>
      <div className="field"><label htmlFor="dl">What did you learn? (optional)</label>
        <textarea id="dl" value={learning} maxLength={2000} style={{ minHeight: 60 }} onChange={(e) => setLearning(e.target.value)} /></div>
      <div className="field"><label htmlFor="dr">Anything else to remember? (optional)</label>
        <textarea id="dr" value={reflection} maxLength={2000} style={{ minHeight: 60 }} onChange={(e) => setReflection(e.target.value)} /></div>
      </details>
      {err && <p className="err" role="alert">{err}</p>}
      <div className="row"><button type="button" className="btn primary lg" onClick={submit} disabled={complete.isPending}>{complete.isPending ? "Recording…" : "Record result"}</button>
        <button type="button" className="btn ghost" onClick={close}>Not yet</button></div>
    </Sheet>
  );
}

/* ------------------------------------------------------------------ reward */

const BONUS_LABEL: Record<string, string> = { first_clear: "First real mission · Level 2", daily_clear: "Daily clear", milestone: "Milestone reached", goal: "Main quest complete", skill_advance: "Skill advanced" };

function Reward({ r, onNext, onQuest }: { r: ProgressResult; onNext: () => void; onQuest: (q: Quest) => void }) {
  const lvl = Object.entries(r.progress.attributes).filter(([, v]) => v.level.after > v.level.before);
  const dev = Object.entries(r.progress.attributes).filter(([, v]) => v.development.after !== v.development.before);
  const total = r.xp.amount + r.bonuses.reduce((a, b) => a + b.amount, 0);
  useEffect(() => { trackQuest("reward.receipt_viewed", "quest_reward", r.quest.id, { lane: r.quest.attribute }); }, [r.quest.id, r.quest.attribute]);
  return (
    <div className="scrim">
      <div className="sheet win" role="dialog" aria-modal="true" aria-label="Quest result" style={acStyle(r.quest.attribute)}>
        <div className="winbody stack stagger reward">
          <div className="mono small" style={{ color: "var(--accent)" }}>[System] {r.quest.outcome === "cleared" ? "Quest cleared." : r.quest.outcome === "partial" ? "Partial clear recorded." : "Attempt recorded."}</div>
          <div><div className="xp">+{total} XP</div><div className="dim small">{r.quest.title}</div></div>
          <div>
            {r.xp.lines.map(([k, v], i) => <div className="xpline" key={i}><span>{k}</span><b>{v}</b></div>)}
            {r.bonuses.map((b, i) => <div className="xpline" key={`b${i}`}><span>{BONUS_LABEL[b.kind] ?? cap(b.kind)}</span><b>+{b.amount}</b></div>)}
          </div>
          {r.quest.outcome === "not_cleared" && <p className="small dim" style={{ margin: 0 }}>Only real progress earns XP. The attempt stays in your record, and the planner learns from it.</p>}
          {r.evidence && <div className="evcard"><b>Evidence logged</b><div className="small dim">{r.evidence.skill}: {cap(r.evidence.kind)} evidence. Skills advance on evidence, not XP.</div></div>}
          {(lvl.length > 0 || r.progress.player.level.after > r.progress.player.level.before || dev.length > 0) && (
            <ul className="notes" style={{ textAlign: "left" }}>
              {r.progress.player.level.after > r.progress.player.level.before && <li>Player level {r.progress.player.level.before} → {r.progress.player.level.after}</li>}
              {r.progress.player.rank.after !== r.progress.player.rank.before && <li>Rank {r.progress.player.rank.before} → {r.progress.player.rank.after}</li>}
              {lvl.map(([k, v]) => <li key={k}>{ATTR[k as AttrKey]?.name ?? k} level {v.level.before} → {v.level.after}</li>)}
              {dev.map(([k, v]) => <li key={`d${k}`}>{ATTR[k as AttrKey]?.name ?? k} development {v.development.before} → {v.development.after}</li>)}
            </ul>)}
          {r.skill_changes.map((c) => <div key={c.skill_id} className="small dim">◇ {c.skill} {isAwakening(c) ? "awakened" : "advanced"}: {c.from} → {c.to}</div>)}
          {r.daily_clear && <div className="banner good">Your core quests are cleared. You can finish for today.</div>}
          {r.achievements.map((a) => <div key={a.code} className="banner" style={{ textAlign: "left" }}><b>Achievement: {a.title}</b><div className="small dim">{a.description}</div></div>)}
          {r.adaptations.length > 0 && <details style={{ textAlign: "left" }}><summary>Planner adjustments ({r.adaptations.length})</summary>
            {r.adaptations.map((a) => <p key={a.code} className="small dim">{a.message}</p>)}
          </details>}
          <div className="row" style={{ justifyContent: "center" }}>
            {r.next_quest && <button type="button" className="btn" onClick={() => onQuest(r.next_quest!)}>Next: {r.next_quest.title}</button>}
            <button type="button" className="btn primary lg" onClick={onNext} autoFocus>Done for today</button>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ skip / reschedule / cancel */

const SKIP_REASONS = ["Out of time", "Low energy", "Not feeling well", "Something came up", "Wrong quest for today"];

function Skip({ q, close }: { q: Quest; close: () => void }) {
  const act = useQuestAction();
  const toast = useToast();
  const [reason, setReason] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const go = async () => {
    try { await act.mutateAsync({ id: q.id, action: "skip", body: { reason } }); toast("Skipped. No penalty; the System will plan around it."); close(); }
    catch (e) { setErr(issues(e)); }
  };
  return (
    <Sheet title="Skip quest" attr={q.attribute} onClose={close} label={`Skip ${q.title}`}>
      <p className="small" style={{ margin: 0 }}>{q.title}</p>
      <div className="row">{SKIP_REASONS.map((r) => <button key={r} type="button" className="chip" aria-pressed={reason === r} onClick={() => setReason(r)}>{r}</button>)}</div>
      <div className="field"><label htmlFor="skr">Reason</label><input id="skr" type="text" value={reason} maxLength={200} onChange={(e) => setReason(e.target.value)} /></div>
      <p className="tiny dim" style={{ margin: 0 }}>Skipping costs nothing. Reasons help the System adjust tomorrow.</p>
      {err && <p className="err" role="alert">{err}</p>}
      <div className="row"><button type="button" className="btn primary" disabled={!reason.trim() || act.isPending} onClick={go}>Skip it</button>
        <button type="button" className="btn ghost" onClick={close}>Back</button></div>
    </Sheet>
  );
}

function addDays(iso: string, n: number) {
  const d = new Date(iso + "T12:00:00"); d.setDate(d.getDate() + n);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function Reschedule({ q, close }: { q: Quest; close: () => void }) {
  const act = useQuestAction();
  const toast = useToast();
  const flow = useQuestFlow();
  const today = todayLocal();
  const [day, setDay] = useState(addDays(today, 1));
  const [needConfirm, setNeedConfirm] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const go = async (confirm = false) => {
    try {
      await act.mutateAsync({ id: q.id, action: "reschedule", body: { date: day, confirm } });
      toast(`Moved to ${fmtDate(day)}.`);
      close();
    } catch (e) {
      if (e instanceof ApiError && e.details?.reschedule_count !== undefined) { setNeedConfirm(true); setErr(e.message); }
      else setErr(issues(e));
    }
  };
  return (
    <Sheet title="Move quest" attr={q.attribute} onClose={close} label={`Move ${q.title}`}>
      <p className="small" style={{ margin: 0 }}>{q.title}</p>
      <div className="row">{[["Today", 0], ["Tomorrow", 1], ["In 2 days", 2], ["Next week", 7]].map(([l, n]) => (
        <button key={l} type="button" className="chip" aria-pressed={day === addDays(today, n as number)} onClick={() => setDay(addDays(today, n as number))}>{l}</button>))}</div>
      <div className="field"><label htmlFor="rsd">Date</label><input id="rsd" type="date" min={today} value={day} onChange={(e) => setDay(e.target.value)} /></div>
      {err && <p className={needConfirm ? "banner warn" : "err"} role="alert">{err}</p>}
      <div className="row">
        {!needConfirm && <button type="button" className="btn primary" disabled={!day || act.isPending} onClick={() => go(false)}>Move it</button>}
        {needConfirm && <><button type="button" className="btn primary" onClick={() => flow.edit(q)}>Redesign it</button>
          <button type="button" className="btn" onClick={() => go(true)}>Move anyway</button></>}
        <button type="button" className="btn ghost" onClick={close}>Back</button>
      </div>
    </Sheet>
  );
}

function Cancel({ q, close }: { q: Quest; close: () => void }) {
  const act = useQuestAction();
  const toast = useToast();
  const [reason, setReason] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const go = async () => {
    try { await act.mutateAsync({ id: q.id, action: "cancel", body: { reason: reason.trim() || null } }); toast("Quest cancelled."); close(); }
    catch (e) { setErr(issues(e)); }
  };
  return (
    <Sheet title="Cancel quest" attr={q.attribute} onClose={close} label={`Cancel ${q.title}`}>
      <p className="small" style={{ margin: 0 }}>Cancel “{q.title}”? It leaves your plan for good. Any XP already earned stays.</p>
      <div className="field"><label htmlFor="cr">Why (optional)</label><input id="cr" type="text" value={reason} maxLength={200} onChange={(e) => setReason(e.target.value)} /></div>
      {err && <p className="err" role="alert">{err}</p>}
      <div className="row"><button type="button" className="btn danger" disabled={act.isPending} onClick={go}>Cancel quest</button>
        <button type="button" className="btn ghost" onClick={close}>Keep it</button></div>
    </Sheet>
  );
}

/* ------------------------------------------------------------------ editor */

function QuestEditor({ q, defaults, close }: { q: Quest | null; defaults: QuestDefaults; close: () => void }) {
  const toast = useToast();
  const refresh = useRefreshAll();
  const [attribute, setAttribute] = useState<AttrKey>(q?.attribute ?? defaults.attribute ?? "career");
  const detail = useAttribute(attribute);
  const goals = useGoals();
  const [f, setF] = useState({
    title: q?.title ?? defaults.title ?? "", kind: q?.kind ?? defaults.kind ?? "daily", skill_id: q?.skill_id ?? defaults.skill_id ?? "",
    goal_id: q?.goal_id ?? defaults.goal_id ?? "", milestone_id: q?.milestone_id ?? defaults.milestone_id ?? "",
    difficulty: q?.difficulty ?? 2, estimated_minutes: q?.estimated_minutes ?? 30, minimum_minutes: q?.minimum_minutes ?? 10,
    priority: q?.priority ?? "medium", description: q?.description ?? "", expected_outcome: q?.expected_outcome ?? "",
    criteria: (q?.completion_criteria ?? []).join("\n"), deadline: q?.deadline ?? "", host_category: q?.host_category ?? "",
    when: q ? "keep" : (defaults.scheduled_date === null ? "pool" : "today"), is_trial: q?.is_trial ?? false,
  });
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = <K extends keyof typeof f>(k: K, v: (typeof f)[K]) => setF((x) => ({ ...x, [k]: v }));
  const flat = (detail.data?.skills ?? []).flatMap((s) => [s, ...(s.children ?? [])]).filter((s) => !s.archived && !s.pattern_only);
  const skills = flat.filter((s) => !s.undiscovered || s.id === f.skill_id);
  const attrGoals = (goals.data ?? []).filter((g) => g.attribute === attribute && ["active", "draft"].includes(g.status));
  const goal = attrGoals.find((g) => g.id === f.goal_id);
  const hostable = attribute === "workout" || attribute === "health" ? "exercise" : attribute === "relationships" ? "relationship" : null;

  const save = async () => {
    setBusy(true); setErr(null);
    const body: Record<string, unknown> = {
      title: f.title.trim(), kind: f.kind, skill_id: f.skill_id || null, goal_id: f.goal_id || null, milestone_id: f.milestone_id || null,
      difficulty: f.difficulty, estimated_minutes: f.estimated_minutes, minimum_minutes: Math.min(f.minimum_minutes, f.estimated_minutes),
      priority: f.priority, description: f.description.trim() || null, expected_outcome: f.expected_outcome.trim() || null,
      completion_criteria: f.criteria.split("\n").map((s) => s.trim()).filter(Boolean), host_category: f.host_category || null,
    };
    try {
      if (q) {
        if (f.deadline) body.deadline = f.deadline; else body.clear_deadline = true;
        await api(`/quests/${q.id}`, { method: "PATCH", body, ifMatch: q.version });
        toast("Quest updated.");
      } else {
        Object.assign(body, { attribute, is_trial: f.kind === "challenge" && f.is_trial, deadline: f.deadline || null,
          scheduled_date: f.when === "today" ? todayLocal() : f.when === "pool" ? null : f.when });
        const created = await api<Quest & { in_plan?: boolean; deferred_reason?: string | null }>("/quests", { method: "POST", body, idempotencyKey: newKey() });
        toast(f.when !== "today" ? "Quest added to your pool. The planner will schedule it."
          : created.in_plan ? "Quest added to today's plan." : `Quest saved, but it didn't fit today${created.deferred_reason ? `: ${created.deferred_reason}` : "."}`);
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
        <div className="field"><label htmlFor="qa">Attribute</label>
          <select id="qa" value={attribute} disabled={!!q} onChange={(e) => { setAttribute(e.target.value as AttrKey); setF((x) => ({ ...x, skill_id: "", goal_id: "", milestone_id: "", host_category: "" })); }}>
            {ATTR_ORDER.map((k) => <option key={k} value={k}>{ATTR[k].name}</option>)}</select></div>
        <div className="field"><label htmlFor="qs">Skill it builds</label>
          <select id="qs" value={f.skill_id} onChange={(e) => set("skill_id", e.target.value)}>
            <option value="">None (XP only)</option>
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
      {!q && <div className="field"><span className="label">When</span>
        <Seg label="When" value={f.when} onChange={(v) => set("when", v)} options={[{ value: "today", label: "Today" }, { value: "pool", label: "Let the System schedule it" }]} /></div>}
      {hostable && <label className="row small"><input type="checkbox" checked={f.host_category === hostable} onChange={(e) => set("host_category", e.target.checked ? hostable : "")} />
        Do this during my {hostable} time instead of focus time</label>}
      {f.kind === "challenge" && !q && <label className="row small"><input type="checkbox" checked={f.is_trial} onChange={(e) => set("is_trial", e.target.checked)} />
        This is a trial: a test of the skill without help, used for rank-ups</label>}
      <div className="field"><label htmlFor="qo">Clear when… (expected outcome)</label><input id="qo" type="text" value={f.expected_outcome} maxLength={1000} onChange={(e) => set("expected_outcome", e.target.value)} /></div>
      <div className="field"><label htmlFor="qc">Checklist, one per line (optional)</label><textarea id="qc" value={f.criteria} style={{ minHeight: 60 }} onChange={(e) => set("criteria", e.target.value)} /></div>
      <div className="field"><label htmlFor="qn">Notes (optional)</label><textarea id="qn" value={f.description} maxLength={4000} style={{ minHeight: 60 }} onChange={(e) => set("description", e.target.value)} /></div>
      {err && <p className="err" role="alert">{err}</p>}
      <div className="row"><button type="button" className="btn primary" disabled={busy || !f.title.trim() || f.estimated_minutes < 1} onClick={save}>{q ? "Save changes" : "Add quest"}</button>
        <button type="button" className="btn ghost" onClick={close}>Cancel</button></div>
    </Sheet>
  );
}
