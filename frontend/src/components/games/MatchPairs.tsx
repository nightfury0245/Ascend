/* Match pairs. Adapted from StudyDeck js/pages/match.js and styles.css `.match-*`
 * (github.com/bendawg2010/StudyDeck, commit f0f02f82ed47264ca8e028fd9a66519b92683bae, Copyright (c) 2026 Ben Burnette, MIT;
 * see public/licenses/studydeck-MIT.txt). Changes: React + typed props, pairs from the quest builder, keyboard buttons,
 * reduced-motion support. This is a practice round: it is checked on the device and pays no XP.
 */
import { useEffect, useMemo, useState } from "react";
import { Confetti } from "./Confetti";

interface TileT { key: string; pair: number; text: string }

function shuffle<T>(a: T[]): T[] {
  const out = [...a];
  for (let i = out.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [out[i], out[j]] = [out[j], out[i]]; }
  return out;
}

export function MatchPairs({ pairs, onDone, onAgain }: { pairs: { term: string; match: string }[]; onDone: (seconds: number, misses: number) => void; onAgain?: () => void }) {
  const tiles = useMemo(() => shuffle(pairs.flatMap((p, i) => [{ key: `t${i}`, pair: i, text: p.term }, { key: `m${i}`, pair: i, text: p.match }] as TileT[])), [pairs]);
  const [picked, setPicked] = useState<TileT | null>(null);
  const [gone, setGone] = useState<Set<number>>(new Set());
  const [wrong, setWrong] = useState<string[]>([]);
  const [misses, setMisses] = useState(0);
  const [start] = useState(() => Date.now());
  const [now, setNow] = useState(Date.now());
  const finished = gone.size === pairs.length;

  useEffect(() => {
    if (finished) { onDone(Math.round((Date.now() - start) / 1000), misses); return; }
    const t = setInterval(() => setNow(Date.now()), 100);
    return () => clearInterval(t);
  }, [finished]); // eslint-disable-line react-hooks/exhaustive-deps

  const tap = (t: TileT) => {
    if (gone.has(t.pair) || wrong.length) return;
    if (!picked) { setPicked(t); return; }
    if (picked.key === t.key) { setPicked(null); return; }
    if (picked.pair === t.pair) { setGone(new Set(gone).add(t.pair)); setPicked(null); return; }
    setWrong([picked.key, t.key]); setMisses(misses + 1); setPicked(null);
    setTimeout(() => setWrong([]), 450);
  };
  const secs = (now - start) / 1000; // the clock stops updating once the board is cleared

  return (
    <div className="match">
      <div className="match-bar">
        <span className="small">{gone.size} / {pairs.length} pairs</span>
        <span className="match-timer" aria-label="Time">{secs.toFixed(1)}s</span>
      </div>
      {finished ? <div className="battle-end" role="status"><Confetti />
        <div className="practice-score">{secs.toFixed(1)}<span>s</span></div>
        <h2>Board cleared{misses ? ` with ${misses} miss${misses > 1 ? "es" : ""}` : " without a miss"}!</h2>
        <p className="small">Practice round, no XP.</p>
        {onAgain && <button type="button" className="btn" onClick={onAgain}>Beat your time</button>}</div>
        : <div className="match-board" role="group" aria-label="Match each idea with its pair">
          {tiles.map((t) => (
            <button type="button" key={t.key} onClick={() => tap(t)} disabled={gone.has(t.pair)} aria-pressed={picked?.key === t.key}
              className={["match-tile", picked?.key === t.key ? "is-selected" : "", wrong.includes(t.key) ? "is-wrong" : "", gone.has(t.pair) ? "is-gone" : ""].join(" ")}>
              {t.text}</button>
          ))}
        </div>}
    </div>
  );
}
