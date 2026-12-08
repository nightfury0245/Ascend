/* Flashcards. Flip card adapted from StudyDeck styles.css `.fc-stage/.fc-card/.fc-face` and js/pages/flashcards.js
 * (github.com/bendawg2010/StudyDeck, commit f0f02f82ed47264ca8e028fd9a66519b92683bae, Copyright (c) 2026 Ben Burnette, MIT;
 * see public/licenses/studydeck-MIT.txt). Changes: React, Ascend colours, keyboard (Space flips), "Again" re-queues the card.
 * Self-rated practice: it pays no XP.
 */
import { useState } from "react";
import { Confetti } from "./Confetti";

export function Flashcards({ cards, onDone }: { cards: { front: string; back: string }[]; onDone: (knew: number) => void }) {
  const [queue, setQueue] = useState(cards.map((_, i) => i));
  const [flipped, setFlipped] = useState(false);
  const [knew, setKnew] = useState(0);
  const [firstTry, setFirstTry] = useState<Set<number>>(new Set(cards.map((_, i) => i)));
  const card = queue[0];

  const rate = (gotIt: boolean) => {
    const [head, ...rest] = queue;
    if (gotIt) {
      const k = knew + (firstTry.has(head) ? 1 : 0);
      setKnew(k);
      if (!rest.length) onDone(k);
      setQueue(rest);
    } else {
      setFirstTry((s) => { const n = new Set(s); n.delete(head); return n; });
      setQueue([...rest, head]);
    }
    setFlipped(false);
  };

  if (card === undefined) return <div className="battle-end" role="status"><Confetti />
    <div className="practice-score">{knew}<span> / {cards.length}</span></div>
    <h2>Deck done!</h2><p className="small">You knew {knew} on the first try. Practice round, no XP.</p></div>;

  return (
    <div className="fc">
      <p className="small" style={{ margin: 0 }}>{cards.length - queue.length} / {cards.length} done · tap the card to flip</p>
      <div className="fc-stage">
        <button type="button" key={card} className={`fc-card ${flipped ? "is-flipped" : ""}`} onClick={() => setFlipped(!flipped)}
          aria-label={flipped ? `Answer: ${cards[card].back}. Tap to see the question.` : `Question: ${cards[card].front}. Tap to see the answer.`}>
          <span className="fc-face fc-face-front"><span className="fc-face-label">Question</span><span className="fc-face-text">{cards[card].front}</span>
            <span className="fc-flip-hint">Tap to flip ↻</span></span>
          <span className="fc-face fc-face-back"><span className="fc-face-label">Answer</span><span className="fc-face-text small-text">{cards[card].back}</span></span>
        </button>
      </div>
      {flipped ? <div className="row"><button type="button" className="btn lg" onClick={() => rate(false)}>Again</button>
        <button type="button" className="btn primary lg" onClick={() => rate(true)}>Got it</button></div>
        : <button type="button" className="btn primary lg" onClick={() => setFlipped(true)}>Show answer</button>}
    </div>
  );
}
