/* Quest Builder: pick a lane, pick how to play, answer a few taps (Strata asks the niche follow-ups), then Strata builds
   the quest in the background with an ETA. Missions become real quests; battles are server-graded practice;
   match and flashcards are practice rounds. One tap of feedback tunes the next build. */
import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, issues } from "../api/client";
import { useRefreshAll } from "../api/hooks";
import type { AttrKey } from "../api/types";
import { ScanIcon } from "../components/ScanIcons";
import { ATTR, Glyph, acStyle, useToast } from "../components/ui";
import { useQuestFlow } from "../flows/QuestFlow";
import { BossBattle, type BattlePlay, type BattleQuestion } from "../components/games/BossBattle";
import { MatchPairs } from "../components/games/MatchPairs";
import { Flashcards } from "../components/games/Flashcards";
import { Ask, Frame, Tile } from "./Scan";
import "../components/games/practice.css";
import "../components/games/games.css";

type Style = "mission" | "battle" | "match" | "flashcards";
type Answer = { q: string; a: string };
type Q = { question: string; options: string[] };
interface Intro {
  lanes: AttrKey[]; styles: { key: Style; label: string; promise: string }[]; fixed: Record<AttrKey, Q[]>;
  max_answers: number; ai_enabled: boolean; saved_answers: Partial<Record<AttrKey, Answer[]>>; builds: Build[];
}
export interface Build {
  id: string; lane: AttrKey; style: Style; style_label: string; status: "building" | "ready" | "failed" | "accepted" | "dismissed";
  eta_seconds: number; elapsed_seconds: number; error: string | null; feedback: string | null; quest_id: string | null;
  xp_awarded: number; completed: boolean; answers: Answer[]; plays?: BattlePlay[]; correct?: number;
  quest?: { title: string; persona: string; why: string; description?: string; minutes?: number; criteria?: string[];
    boss?: string; questions?: BattleQuestion[]; pairs?: { term: string; match: string }[]; cards?: { front: string; back: string }[] };
}
const STEPS = ["Lane", "Style", "About you", "Building", "Your quest"];

export default function QuestBuilderPage() {
  const [params, setParams] = useSearchParams();
  const id = params.get("id");
  const intro = useQuery({ queryKey: ["quest-builder"], queryFn: () => api<Intro>("/quest-builder") });
  const nav = useNavigate();
  if (id) return <BuildView id={id} onNew={() => setParams({})} />;
  if (intro.isLoading) return <div className="loading">Loading…</div>;
  if (!intro.data) return <div className="banner warn" role="alert">{issues(intro.error)}</div>;
  return <Wizard intro={intro.data} onBuilt={(b) => setParams({ id: b })} leave={() => nav("/quests")} />;
}

function Wizard({ intro, onBuilt, leave }: { intro: Intro; onBuilt: (id: string) => void; leave: () => void }) {
  const flow = useQuestFlow();
  const [lane, setLane] = useState<AttrKey | null>(null);
  const [style, setStyle] = useState<Style | null>(null);
  const [answers, setAnswers] = useState<Answer[]>([]);
  const [asked, setAsked] = useState<Q | null>(null);   // a Strata follow-up
  const [thinking, setThinking] = useState(false);
  const [typed, setTyped] = useState("");
  const [err, setErr] = useState("");
  const [useSaved, setUseSaved] = useState<boolean | null>(null);
  const at = !lane ? 0 : !style ? 1 : 2;
  const saved = lane ? intro.saved_answers[lane] : undefined;
  const current: Q | null = lane && answers.length < 2 ? intro.fixed[lane][answers.length] : asked;

  const build = async (list: Answer[]) => {
    setThinking(true); setErr("");
    try { const b = await api<Build>("/quest-builder/builds", { method: "POST", body: { lane, style, answers: list } }); onBuilt(b.id); }
    catch (e) { setErr(issues(e)); setThinking(false); }
  };
  const answer = async (a: string) => {
    if (!current || !a.trim()) return;
    await proceed([...answers, { q: current.question, a: a.trim().slice(0, 200) }]);
  };
  const proceed = async (list: Answer[]) => {
    setAnswers(list); setTyped(""); setAsked(null);
    if (list.length < 2) return;
    if (list.length >= intro.max_answers || !intro.ai_enabled) { void build(list); return; }
    setThinking(true); setErr("");
    try {
      const next = await api<{ done: boolean } & Partial<Q>>("/quest-builder/next-question", { method: "POST", body: { lane, style, answers: list } });
      if (next.done || !next.question || !next.options) { await build(list); return; }
      setAsked({ question: next.question, options: next.options }); setThinking(false);
    } catch { await build(list); } // follow-ups are a bonus; build from what we have
  };
  const back = () => {
    if (answers.length) { setAnswers(answers.slice(0, -1)); setAsked(null); return; }
    if (style) { setStyle(null); setUseSaved(null); return; }
    setLane(null);
  };

  const footer = <>
    {at > 0 && !thinking && <button type="button" className="btn ghost" onClick={back}>Back</button>}
    <span className="spacer" />
    {at === 2 && answers.length >= 2 && !thinking && current && <button type="button" className="btn" onClick={() => void build(answers)}>Build it now</button>}
    <button type="button" className="linkbtn small" onClick={() => flow.create({ scheduled_date: null, ...(lane ? { attribute: lane } : {}) })}>Write one myself</button>
  </>;

  return (
    <div className="scanx" style={acStyle(lane)}>
      <Frame lane={lane ?? "career"} title="New quest" steps={STEPS} at={at} save="" leave={leave} footer={footer}>
        {!intro.ai_enabled && <div className="banner warn" role="status">Strata is switched off right now, so it can't build quests. You can still write one yourself.</div>}

        {at === 0 && <>
          <Ask q="Which part of your life is this quest for?" hint="Pick one lane. The questions that follow are about that lane only." />
          <div className="tiles lanes">
            {intro.lanes.map((k) => <Tile key={k} k={k} label={ATTR[k].name} on={lane === k} plain icon={<Glyph k={k} size={28} />}
              onClick={() => setLane(k)} />)}
          </div>
        </>}

        {at === 1 && lane && <>
          <Ask q="How do you want to play it?" hint={ATTR[lane].epithet} />
          <div className="tiles two">
            {intro.styles.map((s) => <button type="button" key={s.key} className="tile" aria-pressed={style === s.key} onClick={() => setStyle(s.key)}>
              <span className="tile-ic"><ScanIcon k={s.key} /></span><span className="tile-l">{s.label}</span><span className="tile-s">{s.promise}</span>
              <span className="tile-tick" aria-hidden="true"><ScanIcon k="check" size={14} /></span></button>)}
          </div>
        </>}

        {at === 2 && saved && useSaved === null && !thinking && <>
          <Ask q="Use what you told me last time?" hint="Your last answers for this lane:" />
          <ul className="checks">{saved.map((s) => <li key={s.q}><ScanIcon k="check" size={16} /><span><span className="dim">{s.q}</span> {s.a}</span></li>)}</ul>
          <div className="row"><button type="button" className="btn primary lg" disabled={thinking} onClick={() => { setUseSaved(false); void proceed(saved); }}>Yes, use these</button>
            <button type="button" className="btn lg" onClick={() => setUseSaved(false)}>Answer fresh</button></div>
        </>}

        {at === 2 && (!saved || useSaved === false) && !thinking && current && <>
          <Ask q={current.question} hint={answers.length < 2 ? `Question ${answers.length + 1}` : "Strata's follow-up, to find your niche"} />
          <div className="tiles two">
            {current.options.map((o, i) => <Tile key={o} k={`opt-${i}`} label={o} on={false} plain icon={<span className="practice-letter">{String.fromCharCode(65 + i)}</span>} onClick={() => void answer(o)} />)}
          </div>
          <form className="row" onSubmit={(e) => { e.preventDefault(); void answer(typed); }}>
            <input type="text" aria-label="Or type your own answer" placeholder="Or type your own answer" value={typed} maxLength={200}
              onChange={(e) => setTyped(e.target.value)} style={{ flex: 1, minWidth: 0 }} />
            <button type="submit" className="btn" disabled={!typed.trim()}>Answer</button>
          </form>
        </>}

        {thinking && <div className="scanning" role="status"><span className="scanning-line" aria-hidden="true" />
          <b>[System] {answers.length >= 2 && !asked ? "Reading your answers…" : "Starting the build…"}</b>
          <span className="small dim">{answers.length < intro.max_answers ? "Strata is deciding what to ask next. The first question can take up to a minute if it was asleep." : "Handing your answers to Strata."}</span></div>}
        {err && <p className="err" role="alert">{err}</p>}
      </Frame>
    </div>
  );
}

function useTick(on: boolean) {
  const [, set] = useState(0);
  useEffect(() => { if (!on) return; const t = setInterval(() => set((n) => n + 1), 1000); return () => clearInterval(t); }, [on]);
}

function BuildView({ id, onNew }: { id: string; onNew: () => void }) {
  const qc = useQueryClient();
  const nav = useNavigate();
  const toast = useToast();
  const refresh = useRefreshAll();
  const flow = useQuestFlow();
  const key = ["quest-build", id];
  const q = useQuery({ queryKey: key, queryFn: () => api<Build>(`/quest-builder/builds/${id}`),
    refetchInterval: (query) => (query.state.data?.status === "building" ? 2000 : false) });
  const [loadedAt] = useState(() => Date.now());
  const [played, setPlayed] = useState(false);
  const [round, setRound] = useState(0);
  const [busy, setBusy] = useState(false);
  const b = q.data;
  useTick(b?.status === "building");
  if (q.isLoading) return <div className="loading">Loading…</div>;
  if (!b) return <div className="banner warn" role="alert">{issues(q.error)}</div>;
  const set = (next: Build) => qc.setQueryData(key, next);
  const retry = async () => {
    try { const n = await api<Build>("/quest-builder/builds", { method: "POST", body: { lane: b.lane, style: b.style, answers: b.answers } }); nav(`/build?id=${n.id}`); }
    catch (e) { toast(issues(e), true); }
  };
  const accept = async () => {
    setBusy(true);
    try { const r = await api<{ build: Build }>(`/quest-builder/builds/${id}/accept`, { method: "POST" }); set(r.build); refresh(); toast("Mission added to today's quests."); }
    catch (e) { toast(issues(e), true); } finally { setBusy(false); }
  };
  const finished = b.style === "mission" ? b.status === "accepted" : b.style === "battle" ? b.completed : played;
  const step = b.status === "building" ? 3 : 4;

  return (
    <div className="scanx" style={acStyle(b.lane)}>
      <Frame lane={b.lane} title={`New quest · ${b.style_label}`} steps={STEPS} at={step} save="" leave={() => nav("/quests")}
        footer={<><button type="button" className="btn ghost" onClick={onNew}>Build another</button><span className="spacer" />
          {(b.status === "ready" && !finished) && <button type="button" className="linkbtn small" onClick={async () => {
            await api(`/quest-builder/builds/${id}/dismiss`, { method: "POST" }); onNew(); }}>Not this one</button>}</>}>

        {b.status === "building" && <Building b={b} extra={Math.floor((Date.now() - loadedAt) / 1000)} />}

        {b.status === "failed" && <>
          <Ask q="This one didn't come together." hint={b.error ?? "Strata couldn't build it."} />
          <div className="row"><button type="button" className="btn primary lg" onClick={() => void retry()}>Try again</button>
            <button type="button" className="btn lg" onClick={() => flow.create({ scheduled_date: null, attribute: b.lane })}>Write one myself</button></div>
        </>}

        {b.quest && b.status !== "failed" && <>
          <div className="persona" role="note"><span className="mission-l">[System] Built for you</span><p>{b.quest.persona}</p>
            {b.quest.why && <p className="small dim">{b.quest.why}</p>}</div>
          <h1 className="h1" id="scanx-q" style={{ margin: 0 }}>{b.quest.title}</h1>

          {b.style === "mission" && <div className="mission">
            <div className="mission-t"><span className="badge">~{b.quest.minutes} min</span><span className="badge">Full quest XP</span></div>
            <p style={{ margin: 0 }}>{b.quest.description}</p>
            <ul className="checks">{b.quest.criteria?.map((c) => <li key={c}><ScanIcon k="check" size={16} />{c}</li>)}</ul>
            {b.status === "accepted" ? <Link className="btn primary lg" to="/quests">Go to today's quests</Link>
              : <button type="button" className="btn primary lg" disabled={busy} onClick={() => void accept()}>Accept mission</button>}
          </div>}

          {b.style === "battle" && b.quest.questions && b.quest.boss &&
            <BossBattle id={b.id} boss={b.quest.boss} questions={b.quest.questions} plays={b.plays ?? []} xp={b.xp_awarded}
              onAnswer={async (i, sel) => { set(await api<Build>(`/quest-builder/builds/${id}/answers`, { method: "POST", body: { question_index: i, selected_index: sel } })); if (i === (b.quest?.questions?.length ?? 5) - 1) refresh(); }} />}

          {b.style === "match" && b.quest.pairs && <MatchPairs key={round} pairs={b.quest.pairs} onDone={() => setPlayed(true)} onAgain={() => setRound(round + 1)} />}
          {b.style === "flashcards" && b.quest.cards && <Flashcards cards={b.quest.cards} onDone={() => setPlayed(true)} />}

          {finished && <Feedback b={b} onSaved={set} onNew={onNew} />}
          <p className="tiny faint">Game pieces adapted from <a href={`${import.meta.env.BASE_URL}licenses/gist-MIT.txt`} target="_blank" rel="noreferrer">Gist</a> and{" "}
            <a href={`${import.meta.env.BASE_URL}licenses/studydeck-MIT.txt`} target="_blank" rel="noreferrer">StudyDeck</a> (MIT). Built by Strata from your answers; it can make mistakes.</p>
        </>}
      </Frame>
    </div>
  );
}

const STAGES = ["Reading your answers", "Shaping your persona", "Writing your quest", "Checking every answer"];

function Building({ b, extra }: { b: Build; extra: number }) {
  const elapsed = b.elapsed_seconds + extra;
  const frac = Math.min(0.96, elapsed / Math.max(b.eta_seconds, 1));
  const left = Math.max(0, b.eta_seconds - elapsed);
  return <>
    <Ask q={`Strata is building your ${b.style_label.toLowerCase()}`} hint={left > 0 ? `About ${left} s left (estimate ${b.eta_seconds} s).` : "Almost there. Strata is taking a little longer than estimated."} />
    <div className="buildbar" role="progressbar" aria-label="Build progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(frac * 100)}>
      <span style={{ width: `${frac * 100}%` }} /></div>
    <ol className="buildstages">{STAGES.map((s, i) => <li key={s} className={frac * STAGES.length > i + 1 ? "done" : frac * STAGES.length > i ? "now" : ""}>{s}</li>)}</ol>
    <div className="scanning"><span className="scanning-line" aria-hidden="true" /><b>[System] Your answers so far</b>
      <ul className="checks">{b.answers.map((a) => <li key={a.q}><ScanIcon k="check" size={16} /><span><span className="dim">{a.q}</span> {a.a}</span></li>)}</ul></div>
    <p className="small dim">You can leave this screen. The quest will be waiting under Quests when it's ready.</p>
  </>;
}

const FB: [string, string][] = [["spot_on", "Spot on"], ["too_easy", "Too easy"], ["too_hard", "Too hard"], ["not_for_me", "Not for me"]];

function Feedback({ b, onSaved, onNew }: { b: Build; onSaved: (b: Build) => void; onNew: () => void }) {
  const toast = useToast();
  const send = async (value: string) => {
    try { onSaved(await api<Build>(`/quest-builder/builds/${b.id}/feedback`, { method: "POST", body: { value } })); }
    catch (e) { toast(issues(e), true); }
  };
  return <div className="feedback" role="group" aria-label="How did this quest fit you?">
    <b>How did this quest fit you?</b>
    <div className="feedback-row">{FB.map(([k, l]) => <button type="button" key={k} className={`btn ${b.feedback === k ? "primary" : ""}`} aria-pressed={b.feedback === k} onClick={() => void send(k)}>{l}</button>)}</div>
    {b.feedback && <p className="small" role="status">Thanks. Your next {ATTR[b.lane].name} quest will adjust to that. <button type="button" className="linkbtn" onClick={onNew}>Build another</button></p>}
  </div>;
}

/** Quests page strip: builds still cooking or waiting to be played. */
export function BuiltForYou() {
  const q = useQuery({ queryKey: ["quest-builder"], queryFn: () => api<Intro>("/quest-builder"),
    refetchInterval: (query) => (query.state.data?.builds.some((b) => b.status === "building") ? 4000 : false) });
  const builds = q.data?.builds ?? [];
  if (!builds.length) return null;
  return <div className="builtfor" aria-label="Quests Strata built for you">
    {builds.map((b) => <Link key={b.id} to={`/build?id=${b.id}`} className="builtfor-card" style={acStyle(b.lane)}>
      <Glyph k={b.lane} size={16} /><span><b>{b.quest?.title ?? `${b.style_label} for ${ATTR[b.lane].name}`}</b>
        <span className="tiny dim">{b.status === "building" ? `Building · about ${Math.max(0, b.eta_seconds - b.elapsed_seconds)} s` : `Ready · ${b.style_label}`}</span></span>
    </Link>)}
  </div>;
}
