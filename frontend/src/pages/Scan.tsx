/* Career Scan and Workout Scan (docs/vision/ACTIVATION_CORRECTION_2026-11-10.md, INTERACTIVE_SCAN_UI.md).
   Career is one screen: an optional CV, one outcome, one optional note; picking the outcome drafts the route
   (AI Director, or the rules route automatically). Workout ("Scan your Body") asks one question per screen and
   moves on by itself after a single choice. A scan earns nothing: only the route's first real action can. */
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Navigate, useNavigate, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api, issues } from "../api/client";
import { useRefreshAll } from "../api/hooks";
import type { AttrKey, Quest } from "../api/types";
import { useQuestFlow } from "../flows/QuestFlow";
import { SAVE_LABEL, useScanDraft, type Draft, type Route, type ScanView } from "../api/scanDraft";
import { PlayerFigure, ScanIcon } from "../components/ScanIcons";
import { Glyph, acStyle, useToast } from "../components/ui";

type Opt = { key: string; label: string };
interface Catalogue {
  version: string;
  career: { outcomes: Opt[]; clusters: { key: string; label: string; paths: { key: string; label: string; chips: string[] }[] }[] };
  workout: { sports: Opt[]; max_sports: number; goals: Opt[]; starts: Opt[]; environments: Opt[]; equipment: Opt[]; windows: Opt[]; health_scopes: Opt[] };
}
type DraftApi = ReturnType<typeof useScanDraft>;
const STATES = [["already_use", "Already use"], ["want_to_build", "Want to build"], ["not_now", "Not now"]] as const;

// One plain line under each tile: what the choice means for the route.
const SUB: Record<string, string> = {
  interview: "Timed answers, stories, mock practice", learn_skill: "Short, defined exercises", portfolio: "Small public improvements",
  job_search: "A sharper CV and the right roles",
  strength: "Lift, push and carry more", muscle: "Build size over time", endurance: "Go longer without gassing out",
  mobility: "Move with less stiffness", sport_skill: "Drills for the sport you picked", routine: "Small sessions you can repeat",
  beginner: "Starting from zero", returning: "Done it before, rusty now", consistent: "Already training most weeks", not_sure: "We'll start gentle",
  home: "Living room is enough", gym: "Machines and weights", outdoors: "Park, track or trail", class: "Someone else leads",
  none: "Bodyweight only", basic: "Bands, a pair of dumbbells", full: "Everything a gym has",
  morning: "Before the day starts", evening: "After work or study", any: "No fixed time",
  workout_only: "Keep it to training", also_health: "Plan rest days in Health too",
};
const LEVEL: Record<string, number> = { beginner: 1, returning: 2, consistent: 3, not_sure: 0 };

export default function ScanPage({ playerId }: { playerId?: string }) {
  const { lane = "" } = useParams();
  if (lane !== "career" && lane !== "workout") return <Navigate to="/" replace />;
  return <Scan key={`${playerId}_${lane}`} lane={lane} playerId={playerId} />;
}

function Scan({ lane, playerId }: { lane: "career" | "workout"; playerId?: string }) {
  const nav = useNavigate();
  const toast = useToast();
  const cat = useQuery({ queryKey: ["scan-catalogue"], queryFn: () => api<Catalogue>("/scans/catalogue"), staleTime: Infinity });
  const d = useScanDraft(lane, playerId);
  const title = lane === "career" ? "Career Scan" : "Body Scan";
  if (!cat.data || !d.view) return <div className="loading" role="status">{d.state === "offline"
    ? <>Can't reach your saved scan. Reconnect to continue; this device's draft is kept. <button className="btn" onClick={d.retry}>Retry</button></>
    : <>[System] Opening the {title}…</>}</div>;

  const later = async () => { await d.flush(); nav("/"); };
  const notNow = async () => {
    try { await api(`/scans/${lane}/skip`, { method: "POST" }); toast("Skipped. You can scan any time from Status."); nav("/"); }
    catch (e) { toast(issues(e), true); }
  };
  const exits = d.view.status !== "completed" && <button type="button" className="btn ghost sm" onClick={notNow}>Not now</button>;

  return (
    <div className="scanx" style={acStyle(lane)}>
      {d.state === "conflict" && d.theirs && (
        <div className="banner warn" role="alert">
          <b>This scan changed on another device.</b> Which version do you want to keep?
          <div className="row" style={{ marginTop: 8 }}>
            <button type="button" className="btn sm" onClick={() => d.resolve("mine")}>Keep this device's answers</button>
            <button type="button" className="btn sm" onClick={() => d.resolve("theirs")}>Use the other device's answers</button>
          </div>
        </div>
      )}
      {lane === "career" ? <Career cat={cat.data} d={d} exits={exits} leave={later} onDone={() => nav("/")} />
        : <Workout cat={cat.data} d={d} exits={exits} leave={later} onDone={() => nav("/")} />}
    </div>
  );
}

/* ------------------------------------------------------------------ shared frame */

export function Frame({ lane, title, steps, at, save, children, footer, leave }: {
  lane: AttrKey; title: string; steps: string[]; at: number; save: string; children: ReactNode; footer: ReactNode; leave: () => void;
}) {
  return (
    <section className="scanx-win" aria-labelledby="scanx-q">
      <header className="scanx-head">
        <button type="button" className="scanx-close" aria-label="Save and leave" title="Save and leave" onClick={leave}>✕</button>
        <span className="scanx-sigil" aria-hidden="true"><Glyph k={lane} size={16} /></span>
        <span className="scanx-title">{title}</span>
        <span className="spacer" />
        <span className="tiny dim" role="status" aria-live="polite">{save}</span>
      </header>
      <ol className="scanx-steps" aria-label={`Step ${at + 1} of ${steps.length}`}>
        {steps.map((s, i) => <li key={s} className={i < at ? "done" : i === at ? "now" : ""}><span>{s}</span></li>)}
      </ol>
      <div className="scanx-body">{children}</div>
      <footer className="scanx-foot">{footer}</footer>
    </section>
  );
}

export function Ask({ q, hint }: { q: string; hint?: string }) {
  return (
    <div className="scanx-ask">
      <h1 id="scanx-q" className="h1">{q}</h1>
      {hint && <p className="scanx-hint">{hint}</p>}
    </div>
  );
}

/** A big selectable tile. The accessible name is the label; the line under it is a description. */
export function Tile({ k, label, on, onClick, icon, disabled, plain }: {
  k: string; label: string; on: boolean; onClick: () => void; icon?: ReactNode; disabled?: boolean; plain?: boolean;
}) {
  const sub = plain ? undefined : SUB[k];
  const id = `sub-${k}`;
  return (
    <button type="button" className="tile" aria-label={label} aria-pressed={on} aria-describedby={sub ? id : undefined} disabled={disabled} onClick={onClick}>
      <span className="tile-ic">{icon ?? <ScanIcon k={k} />}</span>
      <span className="tile-l">{label}</span>
      {sub && <span className="tile-s" id={id}>{sub}</span>}
      <span className="tile-tick" aria-hidden="true"><ScanIcon k="check" size={14} /></span>
    </button>
  );
}

function Meter({ n }: { n: number }) {
  return <span className="meter" aria-hidden="true">{[1, 2, 3].map((i) => <i key={i} className={i <= n ? "on" : ""} style={{ height: 6 + i * 6 }} />)}</span>;
}

/* ------------------------------------------------------------------ workout: one question per screen */

const W_STEPS = ["Sports", "Goal", "Level", "Place", "Rhythm"];

function Workout({ cat, d, exits, leave, onDone }: { cat: Catalogue; d: DraftApi; exits: ReactNode; leave: () => void; onDone: () => void }) {
  const toast = useToast();
  const w = cat.workout;
  const data = d.data;
  const view = d.view!;
  const fresh = view.proposal && view.proposal.draft_revision === view.revision && view.status !== "completed" ? view.proposal : null;
  const [route, setRoute] = useState<Route | null>(fresh);
  const [busy, setBusy] = useState(false);
  const step = Math.min(5, Math.max(1, Number(data.step ?? 1)));
  const sports = (data.sports as string[]) ?? [];
  const advance = useRef<ReturnType<typeof setTimeout>>();
  useEffect(() => () => clearTimeout(advance.current), []);

  const go = (s: number) => d.update({ step: s });
  /** single choice: record it, then move on by itself (Back undoes) */
  const pick = (field: string, k: string, next: number) => {
    d.update({ [field]: data[field] === k ? null : k });
    clearTimeout(advance.current);
    if (data[field] !== k) advance.current = setTimeout(() => go(next), 320);
  };
  const toggleSport = (k: string) => d.update({ sports: sports.includes(k) ? sports.filter((s) => s !== k) : sports.length < w.max_sports ? [...sports, k] : sports });
  const build = async () => {
    setBusy(true);
    try { await d.flush(); setRoute(await api<Route>("/scans/workout/route", { method: "POST" })); }
    catch (e) { toast(issues(e), true); } finally { setBusy(false); }
  };

  if (route) return (
    <Frame leave={leave} lane="workout" title="Body Scan" steps={[...W_STEPS, "Route"]} at={5} save={SAVE_LABEL[d.state]}
      footer={<><button type="button" className="btn ghost" onClick={() => setRoute(null)}>Change answers</button><span className="spacer" />{exits}</>}>
      <RouteCard lane="workout" view={view} route={route} onDone={onDone} />
    </Frame>
  );

  const ready = !!data.goal && !!data.start && !!data.environment;
  const primary = step === 1 ? <button type="button" className="btn primary lg" onClick={() => go(2)}>{sports.length ? `Continue with ${sports.length}` : "Skip sports"}</button>
    : step === 4 ? <button type="button" className="btn primary lg" disabled={!data.environment} onClick={() => go(5)}>Continue</button>
      : step === 5 ? <button type="button" className="btn primary lg" disabled={!ready || busy || d.state === "conflict"} onClick={build}>{busy ? "Building…" : "Build my route"}</button>
        : null;

  return (
    <Frame leave={leave} lane="workout" title="Body Scan" steps={[...W_STEPS, "Route"]} at={step - 1} save={SAVE_LABEL[d.state]}
      footer={<>{step > 1 && <button type="button" className="btn ghost" onClick={() => go(step - 1)}>Back</button>}{primary}<span className="spacer" />{exits}</>}>
      {view.status === "completed" && step === 1 && <div className="banner good">Your Workout route is active. Change answers to draft a new one.</div>}
      {step === 1 && (
        <div className="scanx-split">
          <PlayerFigure picks={sports} />
          <div className="stack">
            <Ask q="What gets you moving?" hint={`Pick up to ${w.max_sports}. An interest, not a claim about ability.`} />
            <fieldset className="pickset"><legend>Sports and movement ({sports.length}/{w.max_sports})</legend>
              <div className="tiles sm">{w.sports.map((s) => (
                <Tile key={s.key} k={s.key} label={s.label} plain on={sports.includes(s.key)} onClick={() => toggleSport(s.key)}
                  disabled={!sports.includes(s.key) && sports.length >= w.max_sports} />
              ))}</div>
            </fieldset>
          </div>
        </div>
      )}
      {step === 2 && (<>
        <Ask q="What do you want to build?" hint="Choose one. You can change it later." />
        <div className="tiles three">{w.goals.map((o) => <Tile key={o.key} k={o.key} label={o.label} on={data.goal === o.key} onClick={() => pick("goal", o.key, 3)} />)}</div>
      </>)}
      {step === 3 && (<>
        <Ask q="Where are you starting from?" hint="Honest is best: the first session is sized from this." />
        <div className="tiles four">{w.starts.map((o) => (
          <Tile key={o.key} k={o.key} label={o.label} on={data.start === o.key} onClick={() => pick("start", o.key, 4)}
            icon={LEVEL[o.key] ? <Meter n={LEVEL[o.key]} /> : <ScanIcon k="other" />} />
        ))}</div>
      </>)}
      {step === 4 && (<>
        <Ask q="Where will you train?" />
        <div className="tiles four">{w.environments.map((o) => <Tile key={o.key} k={o.key} label={o.label} on={data.environment === o.key}
          onClick={() => d.update({ environment: data.environment === o.key ? null : o.key })} />)}</div>
        <fieldset className="pickset"><legend>Equipment (optional)</legend>
          <div className="tiles three">{w.equipment.map((o) => <Tile key={o.key} k={o.key} label={o.label} on={data.equipment === o.key}
            onClick={() => d.update({ equipment: data.equipment === o.key ? null : o.key })} />)}</div>
        </fieldset>
      </>)}
      {step === 5 && (<>
        <Ask q="What rhythm is realistic?" hint="All optional. Fewer days you keep beats more days you skip." />
        <fieldset className="pickset"><legend>Days a week</legend>
          <div className="days">{[2, 3, 4, 5].map((n) => (
            <button key={n} type="button" className="day" aria-pressed={data.days === n} onClick={() => d.update({ days: data.days === n ? null : n })}>
              <b>{n}</b><span>days</span>
            </button>
          ))}</div>
        </fieldset>
        <fieldset className="pickset"><legend>Best time</legend>
          <div className="tiles three">{w.windows.map((o) => <Tile key={o.key} k={o.key} label={o.label} on={data.window === o.key}
            onClick={() => d.update({ window: data.window === o.key ? null : o.key })} />)}</div>
        </fieldset>
        <fieldset className="pickset"><legend>Use this for</legend>
          <div className="tiles two">{w.health_scopes.map((o) => <Tile key={o.key} k={o.key} label={o.label} on={data.health_scope === o.key}
            icon={<ScanIcon k={o.key === "also_health" ? "evening" : "strength"} />} onClick={() => d.update({ health_scope: data.health_scope === o.key ? null : o.key })} />)}</div>
        </fieldset>
        <p className="tiny dim" style={{ margin: 0 }}>A training preference, not a medical assessment. If you have pain, an injury or clinician guidance, follow that first.</p>
        {!ready && <p className="small" style={{ margin: 0, color: "var(--warn)" }}>Go back and choose a goal, a starting point and a place to build your route.</p>}
      </>)}
    </Frame>
  );
}

/* ------------------------------------------------------------------ career: one screen */

const MAX_CV = 10_000_000;

function readBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(",", 2)[1] ?? "");
    r.onerror = () => reject(r.error);
    r.readAsDataURL(file);
  });
}

function Career({ cat, d, exits, leave, onDone }: { cat: Catalogue; d: DraftApi; exits: ReactNode; leave: () => void; onDone: () => void }) {
  const toast = useToast();
  const view = d.view!;
  const fresh = view.proposal && view.proposal.draft_revision === view.revision ? view.proposal : null;
  const [route, setRoute] = useState<Route | null>(view.status === "completed" ? null : fresh);
  const [building, setBusy] = useState(false);
  const [buildStatus, setBuildStatus] = useState("");
  const [cvBusy, setCvBusy] = useState(false);
  const [cvSkipped, setCvSkipped] = useState(false);
  const [drag, setDrag] = useState(false);
  const [explore, setExplore] = useState(false);
  const run = useRef(0);
  const noteAtDraft = useRef<unknown>(d.data.note ?? "");
  const result = useRef<HTMLDivElement>(null);
  const outcome = d.data.outcome as string | undefined;

  /** Draft the route now. The server picks the AI Director or the rules route; the player never chooses a mode. */
  const draft = async () => {
    const mine = ++run.current;
    setBusy(true);
    setBuildStatus("");
    setTimeout(() => result.current?.scrollIntoView?.({ behavior: "smooth", block: "nearest" }), 50);
    try {
      await d.flush();
      const r = await api<Route>("/scans/career/route/stream", { method: "POST", onStatus: setBuildStatus });
      if (mine === run.current) {
        setRoute(r);
        noteAtDraft.current = d.data.note ?? "";
        setTimeout(() => result.current?.scrollIntoView?.({ behavior: "smooth", block: "start" }), 50);
      }
    } catch (e) { if (mine === run.current) toast(issues(e), true); }
    finally { if (mine === run.current) setBusy(false); }
  };
  const choose = (k: string) => {
    if (k === outcome && route) return;
    d.update({ outcome: k });
    void draft();
  };
  const noteDone = () => { if (outcome && (d.data.note ?? "") !== noteAtDraft.current) void draft(); };

  const upload = async (file: File | undefined) => {
    if (!file) return;
    if (file.size > MAX_CV) { toast("Upload a file under 10 MB.", true); return; }
    setCvBusy(true);
    try {
      d.setView(await api<ScanView>("/scans/career/cv", { method: "POST", body: { filename: file.name, content_base64: await readBase64(file) } }));
      if (outcome) void draft();
    } catch (e) { toast(issues(e), true); } finally { setCvBusy(false); }
  };
  const removeCv = async () => {
    setCvBusy(true);
    try { d.setView(await api<ScanView>("/scans/career/cv", { method: "DELETE" })); if (outcome) void draft(); }
    catch (e) { toast(issues(e), true); } finally { setCvBusy(false); }
  };

  return (
    <Frame leave={leave} lane="career" title="Career Scan" steps={["Choose", "Route"]} at={route ? 1 : 0} save={SAVE_LABEL[d.state]}
      footer={<><span className="spacer" />{exits}</>}>
      {view.status === "completed" && !route && <div className="banner good">Your Career route is active. Pick again to draft a new one.</div>}
      <div className="scanx-extras">
        <div className={`cvcard${drag ? " drag" : ""}`} aria-label="CV (optional)"
          onDragOver={(e) => { if (!view.cv && !cvSkipped) { e.preventDefault(); setDrag(true); } }} onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); void upload(e.dataTransfer.files?.[0]); }}>
          <span className="tile-ic"><ScanIcon k="cv" /></span>
          {view.cv ? (
            <div className="cvcard-t">
              <b>{view.cv.filename}</b>
              <span className="tiny dim">{view.cv.skills.length ? <>Mentions {view.cv.skills.join(", ")}. A mention is not a skill claim.</> : "No skills we recognise in it. That's fine."}</span>
              <span><button type="button" className="linkbtn" disabled={cvBusy} onClick={removeCv}>Remove CV</button></span>
            </div>
          ) : cvSkipped ? (
            <div className="cvcard-t"><b>No CV</b><span><button type="button" className="linkbtn" onClick={() => setCvSkipped(false)}>Add one</button></span></div>
          ) : (
            <div className="cvcard-t">
              <b>Add your CV <span className="dim">(optional)</span></b>
              <span className="tiny dim">We read it once for the skills it mentions and keep only that list, not the file or its text. Remove it any time.</span>
              <span className="row" style={{ gap: 8, marginTop: 4 }}>
                <label className={`btn sm${cvBusy ? " disabled" : ""}`}>
                  {cvBusy ? "Reading…" : "Upload CV"}
                  <input type="file" aria-label="Upload CV" accept=".pdf,.docx,.txt,.md" className="sr-only" disabled={cvBusy}
                    onChange={(e) => { void upload(e.target.files?.[0]); e.target.value = ""; }} />
                </label>
                <button type="button" className="btn ghost sm" onClick={() => setCvSkipped(true)}>Skip for now</button>
              </span>
            </div>
          )}
        </div>
        <Ask q="What would help most right now?" hint="Upload a CV above, or pick a direction to begin without one. Your route appears below." />
        <div className="tiles two">{cat.career.outcomes.map((o) => <Tile key={o.key} k={o.key} label={o.label} on={outcome === o.key} onClick={() => choose(o.key)} />)}</div>
        <div className="field notefield">
          <label htmlFor="scan-note">Anything important to include? (optional)</label>
          <textarea id="scan-note" rows={2} maxLength={500} value={(d.data.note as string) ?? ""} placeholder="e.g. I know Python and have weekends free. Please leave out health details."
            onChange={(e) => d.update({ note: e.target.value })} onBlur={noteDone} />
        </div>
      </div>

      <div ref={result} aria-live="polite">
        {building ? (
          <div className="scanning" role="status">
            <div className="scanning-line" aria-hidden="true" />
            <div className="mono small" style={{ color: "var(--ac, var(--accent))" }}>[System] Scanning your answers</div>
            <b>Building your route…</b>
            {buildStatus && <div className="small">{buildStatus}</div>}
            <div className="tiny dim">{view.ai_enabled === false ? "Drafting from your answers." : "The AI Director is drafting from your answers. If it can't answer, your route is drafted from your answers instead."}</div>
          </div>
        ) : route ? (
          <RouteCard lane="career" view={view} route={route} onDone={onDone} />
        ) : null}
      </div>

      {view.status === "completed" && !route && (
        <div className="stack">
          <button type="button" className="btn ghost sm" aria-expanded={explore} onClick={() => setExplore(!explore)} style={{ alignSelf: "flex-start" }}>Explore paths</button>
          {explore && <ExplorePaths cat={cat} data={d.data} update={d.update} onDraft={draft} />}
        </div>
      )}
    </Frame>
  );
}

/** Advanced follow-up once a Career route exists: the detailed path map and skill chips. Never an entry gate. */
function ExplorePaths({ cat, data, update, onDraft }: { cat: Catalogue; data: Draft; update: (p: Draft) => void; onDraft: () => void }) {
  const paths = cat.career.clusters.flatMap((x) => x.paths);
  const path = paths.find((p) => p.key === data.path);
  const skills = (data.skills as Record<string, string>) ?? {};
  return (
    <div className="stack">
      <div className="clusters">
        {cat.career.clusters.map((cl) => (
          <fieldset key={cl.key} className="pickset">
            <legend>{cl.label}</legend>
            <div className="picks col">
              {cl.paths.map((p) => (
                <button key={p.key} type="button" className="pick" aria-pressed={data.path === p.key}
                  onClick={() => update(data.path === p.key ? { path: null, skills: {} } : { path: p.key, skills: {} })}><span>{p.label}</span></button>
              ))}
            </div>
          </fieldset>
        ))}
      </div>
      {path && (
        <fieldset className="pickset">
          <legend>{path.label} skills: suggestions, not a test</legend>
          <div className="stack" style={{ gap: 8 }}>
            {path.chips.map((chip) => (
              <div key={chip} className="row skillrow">
                <span className="small" style={{ minWidth: 140 }}>{chip}</span>
                <div className="seg" role="group" aria-label={chip}>
                  {STATES.map(([v, l]) => (
                    <button key={v} type="button" aria-pressed={skills[chip] === v}
                      onClick={() => { const n = { ...skills }; if (n[chip] === v) delete n[chip]; else n[chip] = v; update({ skills: n }); }}>{l}</button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </fieldset>
      )}
      <div><button type="button" className="btn" disabled={!data.outcome} onClick={onDraft}>Draft a route with this path</button></div>
    </div>
  );
}

/* ------------------------------------------------------------------ the route, as a quest card */

function RouteCard({ lane, view, route, onDone }: { lane: "career" | "workout"; view: ScanView; route: Route; onDone: () => void }) {
  const toast = useToast();
  const refresh = useRefreshAll();
  const flow = useQuestFlow();
  const [goalTitle, setGoalTitle] = useState(route.goal.title);
  const [quests, setQuests] = useState(route.quests.map((q) => ({ title: q.title, minutes: q.minutes, keep: true })));
  const [editing, setEditing] = useState(false);
  const [money, setMoney] = useState(false);
  const [health, setHealth] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => {   // a redrafted route replaces the edits made to the previous one
    setGoalTitle(route.goal.title);
    setQuests(route.quests.map((q) => ({ title: q.title, minutes: q.minutes, keep: true })));
  }, [route]);
  const origin = route.source === "ai" ? "Drafted by the AI Director from your answers."
    : route.fallback_reason === "ai_unavailable" ? "The AI Director couldn't answer, so this route was drafted from your answers. It works the same."
      : route.fallback_reason === "ai_off" ? "Drafted from your answers (AI use is off in Settings)." : "Drafted from your answers.";
  const first = route.quests[0];
  const set = (i: number, patch: Partial<(typeof quests)[number]>) => setQuests(quests.map((x, j) => (j === i ? { ...x, ...patch } : x)));

  const accept = async () => {
    setBusy(true);
    try {
      const accepted = await api<ScanView>(`/scans/${lane}/accept`, { method: "POST", body: {
        proposal_id: route.id, goal_title: goalTitle.trim().length >= 3 ? goalTitle.trim() : undefined, money, health,
        drop: quests.map((q, i) => (q.keep ? -1 : i)).filter((i) => i >= 0),
        edits: quests.map((q, i) => ({ index: i, title: q.title.trim().length >= 3 ? q.title.trim() : undefined, minutes: q.minutes })).filter((_, i) => quests[i].keep) } });
      refresh();
      onDone();
      const id = accepted.accepted?.quest_ids[0];
      if (id) {
        const quest = await api<Quest>(`/quests/${id}`);
        flow.focus(quest.status === "in_progress" ? quest : await api<Quest>(`/quests/${id}/start`, { method: "POST" }));
      }
    } catch (e) { toast(issues(e), true); } finally { setBusy(false); }
  };

  return (
    <article className="routecard" aria-labelledby="route-title">
      <div className="routecard-top">
        <span className="tile-ic"><ScanIcon k="route" /></span>
        <div>
          <div className="mono tiny" style={{ color: "var(--ac, var(--accent))" }}>[System] Route ready</div>
          <h2 className="h2" id="route-title" style={{ margin: 0 }}>Your {lane === "career" ? "Career" : "Workout"} route</h2>
        </div>
      </div>
      <p style={{ margin: 0 }}>{route.summary}</p>
      <p className="tiny dim" style={{ margin: 0 }}>{origin}</p>

      <div className="mission">
        <div className="mission-l">First mission</div>
        {editing ? (
          <div className="row">
            <input aria-label="Quest 1 title" type="text" value={quests[0].title} maxLength={160} style={{ flex: 1, minWidth: 180 }} onChange={(e) => set(0, { title: e.target.value })} />
            <input aria-label="Quest 1 minutes" type="number" min={2} max={30} value={quests[0].minutes} style={{ width: 80 }}
              onChange={(e) => set(0, { minutes: Math.max(2, Math.min(30, Number(e.target.value) || 2)) })} />
          </div>
        ) : (
          <div className="mission-t"><b>{quests[0].title}</b><span className="badge">{quests[0].minutes} min</span></div>
        )}
        {first.description && <p className="small dim" style={{ margin: 0 }}>{first.description}</p>}
        <ul className="checks">{first.criteria.map((c) => <li key={c}><ScanIcon k="check" size={14} />{c}</li>)}</ul>
        <div className="tiny dim">Finish when the work is done. XP comes from real progress, not from this scan or time spent waiting.</div>
      </div>

      <div className="row">
        <button type="button" className="btn primary lg" disabled={busy} onClick={accept}>{view.status === "completed" ? "Use this route" : "Start first mission"}</button>
        <button type="button" className="btn ghost sm" aria-pressed={editing} onClick={() => setEditing(!editing)}>{editing ? "Done editing" : "Edit details"}</button>
      </div>
      <details className="personal" open={editing}><summary>Route details and optional linked goals</summary>

      {quests.length > 1 && (
        <div className="then">
          <div className="mission-l">Then</div>
          {quests.slice(1).map((q, j) => {
            const i = j + 1;
            return (
              <div key={i} className="then-row" style={{ opacity: q.keep ? 1 : 0.5 }}>
                {editing ? (
                  <>
                    <input aria-label={`Quest ${i + 1} title`} type="text" value={q.title} maxLength={160} disabled={!q.keep} style={{ flex: 1, minWidth: 160 }} onChange={(e) => set(i, { title: e.target.value })} />
                    <input aria-label={`Quest ${i + 1} minutes`} type="number" min={2} max={30} value={q.minutes} disabled={!q.keep} style={{ width: 80 }}
                      onChange={(e) => set(i, { minutes: Math.max(2, Math.min(30, Number(e.target.value) || 2)) })} />
                  </>
                ) : <span style={{ flex: 1 }}>{q.title} <span className="tiny dim">· {q.minutes} min</span></span>}
                <button type="button" className="btn ghost sm" onClick={() => set(i, { keep: !q.keep })}>{q.keep ? "Remove" : "Keep"}</button>
              </div>
            );
          })}
        </div>
      )}

      <div>
        <div className="mission-l">Goal</div>
        {editing ? <input id="route-goal" aria-label="Goal" type="text" value={goalTitle} maxLength={160} style={{ width: "100%" }} onChange={(e) => setGoalTitle(e.target.value)} />
          : <b>{goalTitle}</b>}
        <ol className="path">{route.goal.milestones.map((m) => <li key={m}><span>{m}</span></li>)}</ol>
      </div>

      {(route.assumptions.length > 0 || route.unknowns.length > 0) && (
        <details className="assume">
          <summary>What this route assumes ({route.assumptions.length + route.unknowns.length})</summary>
          <ul className="notes">{[...route.assumptions, ...route.unknowns].map((a, i) => <li key={i}>{a}</li>)}</ul>
        </details>
      )}
      {route.money_candidate && (
        <label className="check small banner"><input type="checkbox" checked={money} onChange={(e) => setMoney(e.target.checked)} />
          <span>{route.money_candidate.reason}. Add a draft Money goal, “{route.money_candidate.title}”? It stays a draft until you activate it.</span></label>
      )}
      {route.health_candidate && (
        <label className="check small banner"><input type="checkbox" checked={health} onChange={(e) => setHealth(e.target.checked)} />
          <span>Add a draft Health goal, “{route.health_candidate.title}”? It stays a draft until you activate it.</span></label>
      )}
      {route.safety_note && <p className="tiny dim" style={{ margin: 0 }}>{route.safety_note}</p>}
      </details>
    </article>
  );
}
