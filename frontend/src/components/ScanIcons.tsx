/* Line icons for the scan tiles (24×24, stroke = currentColor). Decorative: every tile also says its meaning in text. */
import type { ReactNode } from "react";

const P: Record<string, ReactNode> = {
  // sports and movement
  football: <><circle cx="12" cy="12" r="9" /><path d="M12 7.5l4 2.9-1.5 4.7h-5L8 10.4z" /><path d="M12 3v4.5M21 10.4l-5 0M17.5 19.5l-3-4.4M6.5 19.5l3-4.4M3 10.4h5" /></>,
  cricket: <><path d="M4 20l9.5-9.5M13.5 10.5l2-2 4 4-2 2z" /><path d="M15.5 8.5l3-3" /><circle cx="6" cy="7" r="2.2" /></>,
  pickleball: <><rect x="4" y="3" width="10" height="12" rx="4" /><path d="M9 15v6" /><circle cx="18" cy="17" r="2.5" /><path d="M7 7h.01M11 7h.01M7 11h.01M11 11h.01" /></>,
  swimming: <><circle cx="16" cy="6" r="2" /><path d="M5 12l5-3 3 3 3-1.5" /><path d="M2 17c2 0 2-1.5 4-1.5s2 1.5 4 1.5 2-1.5 4-1.5 2 1.5 4 1.5 2-1.5 4-1.5" /><path d="M2 21c2 0 2-1.5 4-1.5s2 1.5 4 1.5 2-1.5 4-1.5 2 1.5 4 1.5 2-1.5 4-1.5" /></>,
  badminton: <><path d="M14 4l6 6-5 2-3-3z" /><path d="M12 9l-8 11M16 4.5l-.5 3M20 10l-3 .5" /><circle cx="5" cy="5" r="1.6" /></>,
  running: <><circle cx="14" cy="4.5" r="2" /><path d="M10 21l2.5-5.5L10 12l3-4 3 3h3" /><path d="M13 8l-4 1-2 3M12.5 15.5L16 18l1 3" /></>,
  cycling: <><circle cx="5.5" cy="16.5" r="3.5" /><circle cx="18.5" cy="16.5" r="3.5" /><path d="M5.5 16.5l4-7h5l4 7M9.5 9.5L12 16.5h1.5M13 6h3" /></>,
  strength: <><path d="M3 9v6M6 7v10M18 7v10M21 9v6M6 12h12" /></>,
  mobility: <><circle cx="12" cy="4.5" r="2" /><path d="M4 9l8 2 8-2M12 11v4l-5 6M12 15l5 6" /></>,
  martial_arts: <><circle cx="9" cy="4.5" r="2" /><path d="M9 7v6l-4 8M9 13l3 3 7-3M9 9l-5 1M9 9l5-2" /></>,
  team_sport: <><circle cx="7" cy="7" r="2.5" /><circle cx="17" cy="7" r="2.5" /><path d="M2.5 19c.5-4 2.5-6 4.5-6s4 2 4.5 6M12.5 19c.5-4 2.5-6 4.5-6s4 2 4.5 6" /></>,
  other: <><circle cx="12" cy="12" r="9" /><path d="M12 8v8M8 12h8" /></>,
  // workout goals
  muscle: <><path d="M5 15c0-4 2-7 5-8l2 3-2 2c2 0 4 1 5 3 1-2 3-2 4 0 1 3-2 6-7 6-4 0-7-2-7-6z" /></>,
  endurance: <><path d="M3 12h4l2-5 4 10 2-5h6" /></>,
  sport_skill: <><circle cx="12" cy="12" r="9" /><circle cx="12" cy="12" r="5" /><circle cx="12" cy="12" r="1.5" /></>,
  routine: <><rect x="3.5" y="5" width="17" height="15" rx="2" /><path d="M3.5 10h17M8 3v4M16 3v4M8.5 15l2 2 4-4" /></>,
  // environment, equipment, time
  home: <><path d="M3 11l9-7 9 7" /><path d="M5.5 9.5V20h13V9.5M10 20v-5h4v5" /></>,
  gym: <><path d="M3 9v6M6 7v10M18 7v10M21 9v6M6 12h12" /><path d="M2 21h20" /></>,
  outdoors: <><path d="M12 3l6 9h-3l4 6H5l4-6H6z" /><path d="M12 18v3" /></>,
  class: <><circle cx="12" cy="6" r="2.5" /><path d="M7 21v-4a5 5 0 0110 0v4" /><path d="M4 11l3 1M20 11l-3 1" /></>,
  none: <><circle cx="12" cy="5" r="2" /><path d="M12 7v7M7 10h10M12 14l-3 7M12 14l3 7" /></>,
  basic: <><path d="M5 10v4M8 8.5v7M16 8.5v7M19 10v4M8 12h8" /></>,
  full: <><rect x="3" y="4" width="18" height="16" rx="1.5" /><path d="M7 4v16M17 4v16M7 12h10M3 9h4M3 15h4M17 9h4M17 15h4" /></>,
  morning: <><path d="M3 18h18M6 18a6 6 0 0112 0" /><path d="M12 5v3M5 9l2 2M19 9l-2 2" /></>,
  evening: <><path d="M19 14.5A8 8 0 019.5 5a7 7 0 109.5 9.5z" /></>,
  any: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
  // career outcomes
  interview: <><path d="M4 5h16v10H9l-5 4z" /><path d="M8 9h8M8 12h5" /></>,
  learn_skill: <><path d="M3 7l9-4 9 4-9 4z" /><path d="M7 9v5c0 1.5 2.5 3 5 3s5-1.5 5-3V9M21 7v6" /></>,
  portfolio: <><rect x="3" y="5" width="18" height="14" rx="1.5" /><path d="M3 9h18M7 13l2 2-2 2M12 17h4" /></>,
  job_search: <><circle cx="12" cy="12" r="9" /><path d="M15.5 8.5l-2 5-5 2 2-5z" /></>,
  // quest builder play styles
  mission: <><path d="M5 21V4M5 4h11l-2 4 2 4H5" /></>,
  battle: <><path d="M14.5 3.5L20 3l-.5 5.5-9 9-5-5z" /><path d="M7 14l-3.5 3.5 3 3L10 17M13 7l4 4" /></>,
  match: <><rect x="3" y="4" width="8" height="7" rx="1.5" /><rect x="13" y="13" width="8" height="7" rx="1.5" /><path d="M11 7.5h3a2 2 0 012 2V13" /></>,
  flashcards: <><rect x="6" y="3" width="14" height="10" rx="1.5" /><path d="M4 7v11.5A1.5 1.5 0 005.5 20H16" /><path d="M10 8h6" /></>,
  // misc
  cv: <><path d="M6 3h8l4 4v14H6z" /><path d="M14 3v4h4M9 12h6M9 15h6M9 18h4" /></>,
  check: <path d="M5 12.5l4.5 4.5L19 7.5" />,
  route: <><circle cx="6" cy="18" r="2.5" /><circle cx="18" cy="6" r="2.5" /><path d="M8.5 18H15a3 3 0 000-6H9a3 3 0 010-6h6.5" /></>,
};

export function ScanIcon({ k, size = 28 }: { k: string; size?: number }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth="1.6"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
      {P[k] ?? P.other}
    </svg>
  );
}

/** A neutral player figure (no gender, body type or skin tone) inside a holo ring; chosen sports orbit it. */
export function PlayerFigure({ picks }: { picks: string[] }) {
  const slots = [[50, 6], [92, 62], [8, 62]];
  return (
    <div className="figure" aria-hidden="true">
      <svg viewBox="0 0 200 200" className="figure-svg">
        <defs>
          <radialGradient id="fg-glow" cx="50%" cy="55%" r="50%">
            <stop offset="0%" stopColor="var(--ac, var(--accent))" stopOpacity=".28" />
            <stop offset="100%" stopColor="var(--ac, var(--accent))" stopOpacity="0" />
          </radialGradient>
        </defs>
        <circle cx="100" cy="104" r="90" fill="url(#fg-glow)" />
        <circle cx="100" cy="104" r="78" className="ring" />
        <circle cx="100" cy="104" r="62" className="ring dashed" />
        <ellipse cx="100" cy="178" rx="38" ry="6" className="floor" />
        {/* a pictogram runner: round head, rounded limbs, nothing that implies gender or body type */}
        <g className="body">
          <circle cx="110" cy="40" r="13" className="head" />
          <path d="M106 60L96 108" className="torso" />
          <path d="M104 68l20 16 16-10" className="limb" />
          <path d="M102 70L84 88l-14 14" className="limb" />
          <path d="M96 108l20 22-4 34" className="limb" />
          <path d="M96 108l-14 28-24 12" className="limb" />
        </g>
      </svg>
      {picks.slice(0, 3).map((p, i) => (
        <span key={p} className="orbit" style={{ left: `${slots[i][0]}%`, top: `${slots[i][1]}%` }}><ScanIcon k={p} size={22} /></span>
      ))}
    </div>
  );
}
