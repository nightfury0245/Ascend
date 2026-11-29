/* Confetti burst, after StudyDeck's styles.css `.confetti` (github.com/bendawg2010/StudyDeck, commit f0f02f8,
 * Copyright (c) 2026 Ben Burnette, MIT; see public/licenses/studydeck-MIT.txt). Rewritten as a React component. */
const COLORS = ["#62A8FF", "#4fe3a1", "#F4C25B", "#FF86B0", "#FF9B5E"];

export function Confetti({ count = 40 }: { count?: number }) {
  return (
    <div className="confetti-layer" aria-hidden="true">
      {Array.from({ length: count }, (_, i) => (
        <span key={i} className="confetti" style={{ left: `${(i * 37) % 100}%`, background: COLORS[i % COLORS.length],
          animationDelay: `${(i % 10) * 0.08}s`, animationDuration: `${2.2 + (i % 5) * 0.3}s` }} />
      ))}
    </div>
  );
}
