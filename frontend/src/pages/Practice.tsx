import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, issues } from "../api/client";
import { GameQuestion } from "../components/games/registry";
import { Win } from "../components/ui";
import { playQuestSound, prepareQuestSound } from "../components/questSound";
import "../components/games/practice.css";

interface Question { id: string; template: string; prompt: string; options: string[] }
interface Answer { question_index: number; selected_index: number; correct: boolean; correct_index: number; explanation: string }
interface Session { id: string; topic: string; context_title: string; source: string; questions: Question[]; answers: Answer[]; completed: boolean; correct: number; xp_awarded: number }
interface Overview { session: Session | null; recommended_topic: string; context_title: string; topics: { key: string; label: string }[] }

export function DailyPracticeCard() {
  const daily = useQuery({ queryKey: ["practice", ""], queryFn: () => api<Overview>("/practice") });
  const saved = daily.data?.session;
  return <Win title={saved?.completed ? "Daily five · complete" : "Daily five · quick challenge"}><div className="winbody stack">
    <p className="small" style={{ margin: 0 }}>{saved?.completed
      ? `${saved.correct} / 5 correct. ${saved.xp_awarded ? `+${saved.xp_awarded} practice XP recorded.` : "Practice recorded."} Put one concept to use in your real quests.`
      : saved ? `${saved.answers.length} / 5 answered. Pick up where you left off; your answers are saved.`
      : "Five quick questions to sharpen a concept. About 2–3 minutes, with an explanation after every answer."}</p>
    <div className="row">{saved?.completed ? <><Link className="btn primary" to="/quests">Back to my quests</Link><Link className="btn ghost" to="/practice">Review today's five</Link></>
      : <Link className="btn" to={saved ? "/practice" : "/practice?start=bank"}>{saved ? "Continue today's five" : "Play daily five"}</Link>}</div>
  </div></Win>;
}

export default function PracticePage() {
  const [params] = useSearchParams();
  const qc = useQueryClient();
  const context = new URLSearchParams();
  for (const key of ["goal_id", "quest_id"]) if (params.get(key)) context.set(key, params.get(key)!);
  const query = useQuery({ queryKey: ["practice", context.toString()], queryFn: () => api<Overview>(`/practice${context.size ? `?${context}` : ""}`) });
  const [session, setSession] = useState<Session | null>(null);
  const [topic, setTopic] = useState("");
  const [index, setIndex] = useState<number | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState("");
  const autoStarted = useRef(false);
  const current = session ?? query.data?.session;
  const at = index ?? (current?.completed ? 5 : current?.answers.length ?? 0);
  const feedback = current?.answers[at];
  const remember = (next: Session) => {
    setSession(next);
    qc.setQueriesData<Overview>({ queryKey: ["practice"] }, old => old ? { ...old, session: next } : old);
  };
  const start = async (mode: "bank" | "ai") => {
    setBusy(true); setError(""); setLoading(mode === "ai" ? "Assembling a challenge for you…" : "Opening your five questions…"); prepareQuestSound();
    try {
      const body = { mode, topic_key: topic || query.data?.recommended_topic,
        ...(params.get("goal_id") ? { goal_id: params.get("goal_id") } : {}),
        ...(params.get("quest_id") ? { quest_id: params.get("quest_id") } : {}) };
      const next = await api<Session>("/practice/sessions", { method: "POST", body });
      remember(next); setIndex(next.completed ? 5 : next.answers.length); setSelected(null);
    } catch (e) { setError(issues(e)); } finally { setBusy(false); setLoading(""); }
  };
  useEffect(() => {
    if (params.get("start") === "bank" && query.data && !query.data.session && !session && !autoStarted.current) {
      autoStarted.current = true;
      void start("bank");
    }
  }, [params, query.data, session]); // explicit Home tap only; the backend also prevents duplicate daily creation
  const check = async () => {
    if (!current || selected === null || busy) return;
    setBusy(true); setError(""); prepareQuestSound();
    try {
      const next = await api<Session>(`/practice/sessions/${current.id}/answers`, { method: "POST", body: { question_index: at, selected_index: selected } });
      setIndex(at); remember(next);
      if (next.answers[at]?.correct) playQuestSound(`practice:${next.id}:${at}`);
      if (next.completed) void qc.invalidateQueries();
    } catch (e) { setError(issues(e)); } finally { setBusy(false); }
  };
  const advance = () => { setIndex(at + 1); setSelected(null); setError(""); };
  return <>
    <div className="topbar"><h1 className="h1">Daily five</h1><span className="spacer" /><Link className="btn ghost" to="/">Back to my day</Link></div>
    <div className="practice-shell">
      {query.isLoading && <p role="status">Loading your challenge…</p>}
      {query.isError && <div className="banner warn"><p role="alert">{issues(query.error)}</p><button className="btn" onClick={() => void query.refetch()}>Try again</button></div>}
      {!current && query.data && <Win title="A small win for your next step"><div className="winbody stack">
        <p className="lede">Five questions. One concept at a time.</p><p className="small">For: {query.data.context_title}</p>
        <div className="field"><label htmlFor="practice-topic">Sharpen a concept</label>
          <select id="practice-topic" value={topic || query.data.recommended_topic} disabled={busy} onChange={(e) => setTopic(e.target.value)}>
            {query.data.topics.map((t) => <option key={t.key} value={t.key}>{t.label}</option>)}
          </select></div>
        <div className="row"><button className="btn primary" disabled={busy} onClick={() => void start("bank")}>Play daily five</button>
          <button className="btn" disabled={busy} onClick={() => void start("ai")}>Generate challenge</button></div>
        <p className="tiny dim">Play an existing set instantly, or let the AI Director assemble checked question templates. Progress saves after every answer. One set a day; up to 10 practice XP.</p>
      </div></Win>}
      {current && at < 5 && <Win title={current.topic} aside={`${at + 1} / 5`}><div className="winbody stack">
        <p className="tiny dim" style={{ margin: 0 }}>For: {current.context_title}</p>
        <div className="practice-progress" role="progressbar" aria-label="Questions answered" aria-valuenow={current.answers.length} aria-valuemin={0} aria-valuemax={5}>
          {current.questions.map((_, i) => <span key={i} className={current.answers[i] ? current.answers[i].correct ? "correct" : "answered" : ""} />)}</div>
        <GameQuestion template={current.questions[at].template} prompt={current.questions[at].prompt} options={current.questions[at].options}
          selected={feedback?.selected_index ?? selected} checked={!!feedback} correctIndex={feedback?.correct_index}
          disabled={busy || !!feedback} onAnswer={setSelected} />
        {feedback ? <div className={`banner ${feedback.correct ? "good" : ""}`} role="status"><b>{feedback.correct ? "Correct. Nice work." : "A useful one to learn."}</b><p className="small">{feedback.explanation}</p></div>
          : <p className="tiny dim">Choose one answer, then check it. There is no countdown.</p>}
        {feedback ? <button className="btn primary lg" onClick={advance}>{at === 4 ? "See my result" : "Next question"}</button>
          : <button className="btn primary lg" disabled={busy || selected === null} onClick={() => void check()}>{busy ? "Checking…" : "Check answer"}</button>}
        <p className="tiny faint">{current.source === "strata_selected" ? "Assembled by the AI Director from checked templates." : current.source.startsWith("bank_ai_") ? "A checked question set is ready; AI selection was unavailable or switched off." : "From the checked practice library."}</p>
      </div></Win>}
      {current && at >= 5 && <Win title="Today's five complete"><div className="winbody stack" aria-live="polite">
        <div className="practice-score">{current.correct}<span> / 5</span></div><h2>{current.xp_awarded ? `+${current.xp_awarded} practice XP` : "Practice recorded"}</h2>
        <p className="small">Two XP per correct answer, up to 10 daily. Practice does not clear your real-world quest or certify skill mastery.</p>
        <details><summary>Review what you learned</summary>{current.questions.map((q, i) => <div className="practice-review" key={q.id}><b>{i + 1}. {q.prompt}</b><p className="small">{current.answers[i]?.explanation}</p></div>)}</details>
        <Link className="btn primary" to="/quests">Back to my real quests</Link><p className="tiny dim">You're done for today. Tomorrow brings another five.</p>
      </div></Win>}
      {loading && <p role="status">{loading}</p>}{error && <p className="err" role="alert">{error} Your recorded answers are saved.</p>}
      <p className="tiny faint"><a href={`${import.meta.env.BASE_URL}licenses/gist-MIT.txt`} target="_blank" rel="noreferrer">Game component credit: Gist · MIT</a></p>
    </div>
  </>;
}
