/* Boss battle: Ascend's own RPG wrapper around the server-graded answer card (MultipleChoice, adapted from Gist).
 * Every correct answer lands a hit on the boss; there are no player lives, timers or penalties.
 * Answers and XP are decided by the backend; this component only shows what the server returned.
 */
import { useEffect, useRef, useState } from "react";
import { MultipleChoice } from "./MultipleChoice";
import { Confetti } from "./Confetti";
import { playQuestSound, prepareQuestSound } from "../questSound";

export interface BattlePlay { question_index: number; selected_index: number; correct: boolean; correct_index: number; explanation: string }
export interface BattleQuestion { prompt: string; options: string[]; template: string }

export function BossBattle({ id, boss, questions, plays, xp, onAnswer }: {
  id: string; boss: string; questions: BattleQuestion[]; plays: BattlePlay[]; xp: number;
  onAnswer: (index: number, selected: number) => Promise<void>;
}) {
  const [at, setAt] = useState(Math.min(plays.length, questions.length));
  const [selected, setSelected] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const top = useRef<HTMLDivElement>(null);
  const [err, setErr] = useState("");
  const hits = plays.filter((p) => p.correct).length;
  const hp = questions.length - hits;
  const play = plays[at];
  const done = at >= questions.length;
  const lastHit = play?.correct;

  const check = async () => {
    if (selected === null || busy) return;
    setBusy(true); setErr(""); prepareQuestSound();
    try { await onAnswer(at, selected); } catch (e) { setErr(e instanceof Error ? e.message : String(e)); }
    finally { setBusy(false); }
  };
  useEffect(() => { if (play?.correct) playQuestSound(`battle:${id}:${at}`); }, [play?.correct, id, at]);

  return (
    <div className="battle" ref={top}>
      <div className={`boss ${play && !done ? (lastHit ? "hit" : "miss") : ""} ${hp === 0 ? "down" : ""}`} aria-live="polite">
        <div className="boss-sprite" aria-hidden="true"><span className="boss-eye" /><span className="boss-eye" /></div>
        <div className="boss-info">
          <b className="boss-name">{boss}</b>
          <div className="boss-hp" role="meter" aria-label={`${boss} health`} aria-valuemin={0} aria-valuemax={questions.length} aria-valuenow={hp}>
            {questions.map((_, i) => <i key={i} className={i < hp ? "on" : ""} />)}
          </div>
          <span className="tiny dim">{hp === 0 ? "Defeated!" : `${hp} / ${questions.length} HP`}</span>
        </div>
        {play && !done && <span className="boss-pop" key={at}>{lastHit ? "−1 HP" : "Blocked"}</span>}
      </div>

      {!done && <>
        <p className="tiny dim" style={{ margin: 0 }}>Round {at + 1} of {questions.length}</p>
        <MultipleChoice prompt={questions[at].prompt} options={questions[at].options}
          selected={play?.selected_index ?? selected} checked={!!play} correctIndex={play?.correct_index}
          disabled={busy || !!play} onAnswer={setSelected} />
        {play ? <div className={`banner ${play.correct ? "good" : ""}`} role="status"><b>{play.correct ? "Direct hit!" : "The boss blocked that one."}</b>
          <p className="small">{play.explanation}</p></div>
          : <p className="tiny dim">Pick an answer, then strike. No timer.</p>}
        {play ? <button type="button" className="btn primary lg" onClick={() => { setAt(at + 1); setSelected(null); top.current?.scrollIntoView?.({ block: "start" }); }}>
          {at === questions.length - 1 ? "See the result" : "Next round"}</button>
          : <button type="button" className="btn primary lg" disabled={busy || selected === null} onClick={() => void check()}>{busy ? "Striking…" : "Strike"}</button>}
        {err && <p className="err" role="alert">{err}</p>}
      </>}

      {done && <div className="battle-end" role="status">
        {hits >= Math.ceil(questions.length / 2) && <Confetti />}
        <div className="practice-score">{hits}<span> / {questions.length}</span></div>
        <h2>{hp === 0 ? `${boss} is down!` : hits ? `${boss} escaped, badly hurt.` : `${boss} wins this round.`}</h2>
        <p className="small">{xp ? `+${xp} practice XP.` : "No practice XP this time (it's capped at 10 a day, shared with Daily five)."} A battle sharpens ideas; it doesn't clear a real quest.</p>
      </div>}
    </div>
  );
}
