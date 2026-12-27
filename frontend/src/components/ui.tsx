import { createContext, useCallback, useContext, useEffect, useId, useRef, useState, type CSSProperties, type ReactNode } from "react";
import type React from "react";
import type { AttrKey, Priority } from "../api/types";
import { ATTR_ORDER } from "../api/types";

export const ATTR: Record<AttrKey, { name: string; color: string; subtitle: string }> = {
  body: { name: "Body", color: "#4FE3A1", subtitle: "Move, eat, sleep, recover" },
  mind: { name: "Mind", color: "#B392FF", subtitle: "Calm, focus, balance" },
  money: { name: "Money", color: "#F4C25B", subtitle: "Earn, save, spend with intent" },
  relationships: { name: "Relationships", color: "#FF86B0", subtitle: "Family, partner, friends" },
  work: { name: "Work & Contribution", color: "#FF9B5E", subtitle: "Your job, studies, home and giving back" },
  learning: { name: "Learning", color: "#62A8FF", subtitle: "Skills, reading, hobbies, creativity" },
};
export const STRENGTH: Record<Priority, { name: string; text: string; level: number }> = {
  dormant: { name: "Resting", text: "No quests for now. Everything you’ve built stays.", level: 0 },
  maintain: { name: "Light", text: "A small share of your time. Anything you do here counts.", level: 1 },
  grow: { name: "Steady", text: "A middle share of your time.", level: 2 },
  focus: { name: "Strong", text: "The biggest share of your time.", level: 3 },
};
export const STRENGTHS: Priority[] = ["dormant", "maintain", "grow", "focus"];
export const STATES = ["Undiscovered", "Aware", "Learning", "Practicing", "Capable", "Proven", "Mastered"];
export const acStyle = (k: AttrKey | null | undefined): CSSProperties => ({ ["--ac" as string]: k ? ATTR[k].color : "var(--accent)" });
export const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1).replace(/_/g, " ");

const GLYPHS: Record<AttrKey, ReactNode> = {
  body: <path d="M3 12h4l2-5 4 10 2-5h6" />,
  mind: <><path d="M3 9c3-4 6-4 9 0s6 4 9 0" /><path d="M3 16c3-4 6-4 9 0s6 4 9 0" /></>,
  money: <><path d="M4 18l5-5 4 3 7-8" /><path d="M15 8h5v5" /></>,
  relationships: <><circle cx="9" cy="12" r="5" /><circle cx="15" cy="12" r="5" /></>,
  work: <path d="M12 3v5M12 16v5M3 12h5M16 12h5M6 6l3 3M15 15l3 3M18 6l-3 3M9 15l-3 3" />,
  learning: <><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></>,
};

export function Glyph({ k, size = 18 }: { k: AttrKey; size?: number }) {
  return <svg className="ag" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={ATTR[k].color} strokeWidth={1.7}
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{GLYPHS[k]}</svg>;
}

const ICONS: Record<string, ReactNode> = {
  status: <><path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z" /><circle cx="12" cy="10" r="2.6" /><path d="M7.5 16.2c1.2-2 2.7-3 4.5-3s3.3 1 4.5 3" /></>,
  lanes: <><path d="M12 3l7.8 4.5v9L12 21l-7.8-4.5v-9z" /><path d="M12 8l3.5 2v4L12 16l-3.5-2v-4z" /></>,
  quests: <><path d="M6 3h9l3 3v15H6z" /><path d="M9 9h6M9 13h6M9 17h3" /></>,
  chronicle: <><path d="M4 19h16" /><path d="M6 15l4-4 3 3 5-6" /><circle cx="18" cy="8" r="1.4" /></>,
  player: <><path d="M4 7h10M18 7h2M4 17h4M12 17h8" /><circle cx="16" cy="7" r="2" /><circle cx="10" cy="17" r="2" /></>,
  add: <path d="M12 5v14M5 12h14" />,
  today: <><circle cx="12" cy="12" r="4" /><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6L7 7M17 17l1.4 1.4M18.4 5.6L17 7M7 17l-1.4 1.4" /></>,
  calendar: <><rect x="3.5" y="5" width="17" height="15" rx="2" /><path d="M3.5 10h17M8 3v4M16 3v4" /></>,
  library: <path d="M5 4v16M9 4v16M13 5l5 15M3 20h18" />,
  build: <path d="M5 21V4M5 4h11l-2 4 2 4H5" />,
};
export function Icon({ name }: { name: string }) {
  return <svg viewBox="0 0 24 24" width={22} height={22} fill="none" stroke="currentColor" strokeWidth={1.6} strokeLinejoin="round" strokeLinecap="round" aria-hidden="true">{ICONS[name]}</svg>;
}
export const Sigil = () => (
  <svg viewBox="0 0 40 40" width={38} height={38} role="img" aria-label="Ascend"><path d="M20 2l18 18-18 18L2 20z" fill="none" stroke="var(--accent)" strokeWidth={1.5} /><path d="M20 9l11 11-11 11L9 20z" fill="none" stroke="var(--accent)" strokeOpacity={0.5} /><circle cx="20" cy="20" r="3" fill="var(--accent)" /></svg>
);

export function Win({ title, aside, attr, children, className = "" }: { title: string; aside?: ReactNode; attr?: AttrKey | null; children: ReactNode; className?: string }) {
  return (
    <section className={`win ${className}`} style={acStyle(attr)}>
      <div className="winhead"><span className="gem" /><h2>{title}</h2>{aside !== undefined && <span className="aside">{aside}</span>}</div>
      {children}
    </section>
  );
}

export function Seg<T extends string | number>({ value, options, onChange, label, full = false }: { value: T | null; options: { value: T; label: string }[]; onChange: (v: T) => void; label: string; full?: boolean }) {
  return (
    <div className={`seg ${full ? "full" : ""}`} role="group" aria-label={label}>
      {options.map((o) => <button key={String(o.value)} type="button" aria-pressed={value === o.value} onClick={() => onChange(o.value)}>{o.label}</button>)}
    </div>
  );
}

export function Pips({ state, claim = false }: { state: number; claim?: boolean }) {
  return <span className="pips" aria-label={STATES[state]}>{[1, 2, 3, 4, 5, 6].map((i) => <i key={i} className={i <= state ? (claim ? "claim" : "on") : ""} />)}</span>;
}

export function Bar({ fraction, attr }: { fraction: number; attr?: AttrKey }) {
  return <div className={`xpbar ${attr ? "ax" : ""}`} style={acStyle(attr)}><i style={{ width: `${Math.max(0, Math.min(100, fraction * 100))}%` }} /></div>;
}

/** Strength in one glance: its name and three bars. */
export function Strength({ k, p }: { k: AttrKey; p: Priority }) {
  const s = STRENGTH[p];
  return <span className={`str ${s.level > 1 ? "up" : ""}`} style={acStyle(k)}>{s.name}
    <span className="meter" aria-hidden="true">{[1, 2, 3].map((i) => <i key={i} className={i <= s.level ? "on" : ""} style={{ height: 4 + i * 5 }} />)}</span></span>;
}

/** The emblem (CHAR-01). It gains detail with the days the Player has shown up, and never loses any. */
export function Emblem({ stage, size = 66 }: { stage: number; size?: number }) {
  const id = useId().replace(/:/g, "");
  const wing = <><path d="M19 42L4 30l5 32 12 12" /><path d="M20 60L9 58l6 22 13 8" /></>;
  const s = stage;
  return (
    <svg className="emb" width={size} height={size * 1.1} viewBox="0 0 120 132" fill="none" stroke="#c9b3ff" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" role="img" aria-label="Your emblem">
      <defs>
        <linearGradient id={`${id}a`} x1="0" y1="0" x2="1" y2="1"><stop stopColor="#7a5cff" /><stop offset="1" stopColor="#1a1240" /></linearGradient>
        <linearGradient id={`${id}b`} x1="0" y1="0" x2="0" y2="1"><stop stopColor="#fff" /><stop offset=".5" stopColor="#d9c8ff" /><stop offset="1" stopColor="#7f5cff" /></linearGradient>
      </defs>
      {s > 4 && <circle cx="60" cy="66" r="64" stroke="#5b3fc4" />}
      {s > 3 && <><circle cx="60" cy="66" r="58" stroke="#8f78e8" strokeDasharray="2 7" /><path d="M60 1v7M14 20l5 5M106 20l-5 5" stroke="#e9dfff" /></>}
      {s > 2 && <g fill="#2a1c5c">{wing}<g transform="translate(120 0) scale(-1 1)">{wing}</g></g>}
      <path d="M60 14l38 16v36q0 34-38 54-38-20-38-54V30z" fill={s ? `url(#${id}a)` : "#0d0a24"} />
      {s > 0 && <><path d="M60 14v106q-38-20-38-54V30z" fill="#fff" fillOpacity=".09" stroke="none" /><path d="M60 27l26 11v28q0 25-26 40-26-15-26-40V38z" strokeWidth={1.5} /></>}
      {s > 1 && <path d="M34 52l26 14 26-14M38 80l22-14 22 14M60 27v14M60 90v16" strokeWidth={1.5} strokeOpacity=".8" />}
      <path d={s > 1 ? "M60 44l15 22-15 22-15-22z" : "M60 50l10 14-10 14-10-14z"} fill={s ? `url(#${id}b)` : "none"} strokeWidth={1.5} />
      {s > 1 && <path d="M45 66h30M60 44v44" stroke="#5b3fc4" strokeWidth={1} />}
      {s > 2 && <path d="M44 14l16-11 16 11M52 12l8-5 8 5" stroke="#e9dfff" />}
    </svg>
  );
}

export function useWidth(): number {
  const [w, set] = useState(() => Math.max(320, window.innerWidth));
  useEffect(() => { const on = () => set(Math.max(320, window.innerWidth)); window.addEventListener("resize", on); return () => window.removeEventListener("resize", on); }, []);
  return w;
}

const LANE_LABEL: Partial<Record<AttrKey, string[]>> = { work: ["Work &", "Contribution"] };
/** The life chart (UI-01). Each lane is drawn on its own fair scale (`reach`, 0.3 to 1), so nothing ever looks empty and
    time away never shrinks it. A bigger ring means more of the week goes there right now. */
export function Radar({ data, big = false, onSelect }: { data: { attribute: AttrKey; level: number; reach: number; priority: Priority }[]; big?: boolean; onSelect?: (k: AttrKey) => void }) {
  const id = useId().replace(/:/g, ""), inner = useWidth(), nar = inner < 440;
  const W = nar ? inner - 62 : 376, X = nar ? W / 2 : 180, Y = nar ? 158 : 150, R = nar ? Math.min(104, W / 2 - 26) : 92;
  const lanes = ATTR_ORDER.map((k) => data.find((d) => d.attribute === k) ?? { attribute: k, level: 1, reach: 0.3, priority: "maintain" as Priority });
  const pt = (n: number, r: number) => { const a = ((n * 60 - 90) * Math.PI) / 180; return [X + Math.cos(a) * r, Y + Math.sin(a) * r]; };
  const poly = (f: (n: number) => number) => lanes.map((_, n) => pt(n, f(n)).map((v) => v.toFixed(1)).join()).join(" ");
  return (
    <svg className={`radar ${big ? "big" : ""}`} style={nar ? { maxWidth: W } : undefined} viewBox={`${nar ? 0 : -8} 0 ${W} ${nar ? 330 : 312}`} role="group"
      aria-label={`Your life so far. ${lanes.map((d) => `${ATTR[d.attribute].name} level ${d.level}`).join(", ")}`}>
      <defs><radialGradient id={id} gradientUnits="userSpaceOnUse" cx={X} cy={Y} r={R}><stop stopColor="#2d6bff" stopOpacity=".18" /><stop offset="1" stopColor="#41dcff" stopOpacity=".5" /></radialGradient></defs>
      {[1, 0.75, 0.5, 0.25].map((f) => <polygon key={f} points={poly(() => R * f)} fill={f === 1 ? "rgba(65,220,255,.03)" : "none"} stroke={`rgba(86,196,255,${f === 1 ? 0.45 : 0.17})`} />)}
      {lanes.map((d, n) => { const [x, y] = pt(n, R); return <path key={d.attribute} d={`M${X} ${Y}L${x} ${y}`} stroke="rgba(86,196,255,.17)" />; })}
      <polygon className="poly" points={poly((n) => R * lanes[n].reach)} fill={`url(#${id})`} stroke="#41dcff" strokeWidth={2} strokeLinejoin="round" />
      {lanes.map((d, n) => {
        const [x, y] = pt(n, R * d.reach), c = ATTR[d.attribute].color, ring = { focus: 11, grow: 8, maintain: 0, dormant: 0 }[d.priority];
        return <g key={d.attribute}>{ring > 0 && <circle cx={x} cy={y} r={ring} fill="#05101f" stroke={c} strokeWidth={1.8} style={{ filter: `drop-shadow(0 0 5px ${c})` }} />}<circle cx={x} cy={y} r={4.5} fill={c} /></g>;
      })}
      {lanes.map((d, n) => {
        const t = LANE_LABEL[d.attribute] ?? [ATTR[d.attribute].name];
        let [x, y] = pt(n, R + 23), a: "middle" | "start" | "end" = n % 3 === 0 ? "middle" : n < 3 ? "start" : "end";
        y = n === 0 ? y - 12 : n === 3 ? y + 10 : y - (t.length > 1 ? 9 : 2);
        if (nar && n % 3) { const left = n > 3, vy = pt(n, R)[1]; x = left ? 2 : W - 2; a = left ? "start" : "end"; y = n === 1 || n === 5 ? vy - 34 : vy + 30; }
        const open = () => onSelect?.(d.attribute);
        return (
          <g key={d.attribute} className="rlabel" role="button" tabIndex={onSelect ? 0 : -1} aria-label={`Open ${ATTR[d.attribute].name}`} onClick={open}
            onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } }}>
            <rect x={a === "middle" ? x - 50 : a === "start" ? x - 6 : x - 92} y={y - 16} width={98} height={t.length * 15 + 22} fill="transparent" />
            <text x={x} y={y} textAnchor={a} fill={ATTR[d.attribute].color} fontSize={13.5} fontWeight={600}>{t.map((w, j) => <tspan key={w} x={x} dy={j ? 15 : 0}>{w}</tspan>)}</text>
            <text x={x} y={y + (t.length - 1) * 15 + 14} textAnchor={a} fill="#8ea8c4" fontSize={12}>Lv {d.level}</text>
          </g>
        );
      })}
    </svg>
  );
}

export function LineChart({ series, max = 100, height = 150, label }: { series: { name: string; color: string; points: { x: string; y: number }[] }[]; max?: number; height?: number; label: string }) {
  const inner = useWidth(), w = inner < 700 ? inner - 62 : 620, pl = 30, pb = 22, all = series.flatMap((s) => s.points.map((p) => p.x));
  const xs = Array.from(new Set(all)).sort();
  if (xs.length === 0) return <p className="empty">No history yet. It appears after your first day closes.</p>;
  const X = (x: string) => pl + (xs.length === 1 ? (w - pl - 14) / 2 : (xs.indexOf(x) * (w - pl - 14)) / (xs.length - 1));
  const Y = (v: number) => height - pb - (v / max) * (height - pb - 8);
  const ticks = [0, max / 2, max];
  return (
    <svg className="chart" style={{ maxWidth: w }} viewBox={`0 0 ${w} ${height}`} role="img" aria-label={label}>
      {ticks.map((t) => <g key={t}><line className="grid" x1={pl} x2={w - 14} y1={Y(t)} y2={Y(t)} /><text x={pl - 6} y={Y(t) + 4} textAnchor="end">{Math.round(t)}</text></g>)}
      {series.map((s) => s.points.length > 0 && (
        <g key={s.name}>
          <polyline fill="none" stroke={s.color} strokeWidth={2} points={s.points.map((p) => `${X(p.x)},${Y(p.y)}`).join(" ")} />
          <circle cx={X(s.points[s.points.length - 1].x)} cy={Y(s.points[s.points.length - 1].y)} r={3.5} fill={s.color} />
        </g>
      ))}
      <text x={pl} y={height - 5}>{xs[0].slice(5)}</text>
      <text x={w - 14} y={height - 5} textAnchor="end">{xs[xs.length - 1].slice(5)}</text>
    </svg>
  );
}

export function Typewriter({ text }: { text: string }) {
  const [shown, setShown] = useState(text);
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) { setShown(text); return; }
    let i = 0;
    setShown("");
    const t = setInterval(() => { i += 2; setShown(text.slice(0, i)); if (i >= text.length) clearInterval(t); }, 22);
    return () => clearInterval(t);
  }, [text]);
  return <span className="sysmsg" aria-live="polite">{shown}<span className="cur" /></span>;
}

/* Toasts */
const ToastCtx = createContext<(msg: string, error?: boolean) => void>(() => {});
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<{ msg: string; error: boolean } | null>(null);
  const timer = useRef<number>();
  const show = useCallback((msg: string, error = false) => {
    setToast({ msg, error });
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setToast(null), 3200);
  }, []);
  return <ToastCtx.Provider value={show}>{children}{toast && <div className={`toast ${toast.error ? "error" : ""}`} role="status">{toast.msg}</div>}</ToastCtx.Provider>;
}
export const useToast = () => useContext(ToastCtx);

export function fmtTime(iso: string) {
  return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}
export function fmtDate(iso: string) {
  return new Date(iso.length === 10 ? iso + "T12:00:00" : iso).toLocaleDateString([], { day: "numeric", month: "short" });
}
export function todayLocal(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
/** Local calendar day `n` days from today. */
export function dayFrom(n: number): string {
  const d = new Date(); d.setDate(d.getDate() + n);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
/** "Tomorrow", or "Mon 29 Dec". */
export const dayLabel = (iso: string) => iso === dayFrom(1) ? "Tomorrow" : new Date(iso + "T12:00:00").toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" });
/** A range of dates, "4 Apr – 19 Jun". The year shows once a date leaves this one. */
export function rangeLabel(r: { from: string; to: string }): string {
  const f = (iso: string) => { const d = new Date(iso + "T12:00:00"); return d.toLocaleDateString("en-GB", { day: "numeric", month: "short", ...(d.getFullYear() !== new Date().getFullYear() && Math.abs(d.getTime() - Date.now()) > 330 * 864e5 ? { year: "numeric" } : {}) }); };
  return `${f(r.from)} – ${f(r.to)}`;
}

/** A dialog over the page: the page behind is inert, focus moves in, and goes back when it closes. */
export function useDialog(ref: React.RefObject<HTMLElement>) {
  useEffect(() => {
    const from = document.activeElement as HTMLElement | null, app = document.getElementById("app-shell");
    app?.setAttribute("inert", "");
    document.body.style.overflow = "hidden";
    ref.current?.focus({ preventScroll: true });
    return () => {
      app?.removeAttribute("inert");
      document.body.style.overflow = "";
      setTimeout(() => { if (from?.isConnected && !document.querySelector("[aria-modal=true]")) from.focus({ preventScroll: true }); }, 0);
    };
  }, [ref]);
}
