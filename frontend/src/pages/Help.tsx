import { useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";

/** SAFE-01. No game language, colours or rewards here. The words and the phrase list need review by a mental-health
    professional before any public release. */
export default function HelpPage() {
  const nav = useNavigate();
  const h = useRef<HTMLHeadingElement>(null);
  useEffect(() => { h.current?.focus(); }, []);
  return (
    <main className="help"><div>
      <h1 ref={h} tabIndex={-1}>You don’t have to carry this alone</h1>
      <p>If you might be in danger, or you’re thinking about hurting yourself, please talk to someone now.</p>
      <div className="num"><a href="tel:14416">Call 14416</a></div>
      <p>Tele-MANAS is free in India and open all day, every day. You can also call <a href="tel:18008914416" style={{ whiteSpace: "nowrap", color: "inherit" }}>1-800-891-4416</a>.</p>
      <p>If someone you trust is nearby, tell them how you’re feeling.</p>
      <div><button type="button" className="btn" onClick={() => nav("/")}>Return to Ascend</button></div>
    </div></main>
  );
}
