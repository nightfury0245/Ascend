import { createContext, useCallback, useContext, useEffect, useRef, useState, type CSSProperties, type ReactNode } from "react";
import type { AttrKey } from "../api/types";
import { ATTR_ORDER } from "../api/types";

export const ATTR: Record<AttrKey, { name: string; color: string; epithet: string }> = {
  money: { name: "Money", color: "#F4C25B", epithet: "Day-to-day stability and intentional spending" },
  career: { name: "Career", color: "#62A8FF", epithet: "Craft, job search and professional momentum" },
  relationships: { name: "Relationships", color: "#FF86B0", epithet: "Deliberate care for the people you choose" },
  workout: { name: "Workout", color: "#FF9B5E", epithet: "Training and physical activity" },
  health: { name: "Health", color: "#4FE3A1", epithet: "Recovery, energy and sustainable routines" },
};
export const STATES = ["Undiscovered", "Aware", "Learning", "Practicing", "Capable", "Proven", "Mastered"];
export const acStyle = (k: AttrKey | null | undefined): CSSProperties => ({ ["--ac" as string]: k ? ATTR[k].color : "var(--accent)" });
export const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1).replace(/_/g, " ");

const GLYPHS: Record<AttrKey, ReactNode> = {
  money: <><path d="M4 18l5-5 4 3 7-8" /><path d="M15 8h5v5" /></>,
  career: <><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></>,
  relationships: <><circle cx="9" cy="12" r="5" /><circle cx="15" cy="12" r="5" /></>,
  workout: <path d="M13 2L4 14h7l-1 8 9-12h-7z" />,
  health: <path d="M3 12h4l2-5 4 10 2-5h6" />,
};

export function Glyph({ k, size = 18 }: { k: AttrKey; size?: number }) {
  return <svg className="ag" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={ATTR[k].color} strokeWidth={1.7}
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{GLYPHS[k]}</svg>;
}

const ICONS: Record<string, ReactNode> = {
  status: <><path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z" /><circle cx="12" cy="10" r="2.6" /><path d="M7.5 16.2c1.2-2 2.7-3 4.5-3s3.3 1 4.5 3" /></>,
  attributes: <><path d="M12 3l7.8 4.5v9L12 21l-7.8-4.5v-9z" /><path d="M12 8l3.5 2v4L12 16l-3.5-2v-4z" /></>,
  quests: <><path d="M6 3h9l3 3v15H6z" /><path d="M9 9h6M9 13h6M9 17h3" /></>,
  chronicle: <><path d="M4 19h16" /><path d="M6 15l4-4 3 3 5-6" /><circle cx="18" cy="8" r="1.4" /></>,
  player: <><path d="M4 7h10M18 7h2M4 17h4M12 17h8" /><circle cx="16" cy="7" r="2" /><circle cx="10" cy="17" r="2" /></>,
};
export function Icon({ name }: { name: string }) {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.6} strokeLinejoin="round" strokeLinecap="round" aria-hidden="true">{ICONS[name]}</svg>;
}
export const Sigil = () => (
  <svg viewBox="0 0 40 40" width={38} height={38} role="img" aria-label="The System"><path d="M20 2l18 18-18 18L2 20z" fill="none" stroke="var(--accent)" strokeWidth={1.5} /><path d="M20 9l11 11-11 11L9 20z" fill="none" stroke="var(--accent)" strokeOpacity={0.5} /><circle cx="20" cy="20" r="3" fill="var(--accent)" /></svg>
);

export function Win({ title, aside, attr, children, className = "" }: { title: string; aside?: ReactNode; attr?: AttrKey | null; children: ReactNode; className?: string }) {
  return (
    <section className={`win ${className}`} style={acStyle(attr)}>
      <div className="winhead"><span className="gem" /><h2>{title}</h2>{aside !== undefined && <span className="aside">{aside}</span>}</div>
      {children}
    </section>
  );
}

export function Seg<T extends string | number>({ value, options, onChange, label }: { value: T | null; options: { value: T; label: string }[]; onChange: (v: T) => void; label: string }) {
  return (
    <div className="seg" role="group" aria-label={label}>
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

/* One axis per lane. Axes are clickable and keyboard-accessible. */
export function Radar({ data, big = false, onSelect, selected, highlight }: { data: { attribute: AttrKey; development: number; priority?: string }[]; big?: boolean; onSelect?: (k: AttrKey) => void; selected?: AttrKey | null; highlight?: AttrKey | null }) {
  const ordered = ATTR_ORDER.map((k) => data.find((d) => d.attribute === k) ?? { attribute: k, development: 0 });
  const n = ATTR_ORDER.length, cx = 150, cy = 140, R = big ? 104 : 92;
  const pt = (i: number, r: number) => { const a = -Math.PI / 2 + (i * 2 * Math.PI) / n; return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; };
  const val = (d: { development: number }) => (R * Math.max(2, Math.min(100, d.development))) / 100;
  return (
    <svg className={`radar ${big ? "big" : ""}`} viewBox="0 0 300 280" role="img"
      aria-label={`Development: ${ordered.map((d) => `${ATTR[d.attribute].name} ${d.development}`).join(", ")}`}>
      {[0.25, 0.5, 0.75, 1].map((f) => <polygon key={f} points={ordered.map((_, i) => pt(i, R * f).join(",")).join(" ")} fill="none" stroke="var(--line)" />)}
      {ordered.map((_, i) => { const [x, y] = pt(i, R); return <line key={i} x1={cx} y1={cy} x2={x} y2={y} stroke="var(--line)" />; })}
      <polygon points={ordered.map((d, i) => pt(i, val(d)).join(",")).join(" ")} fill="var(--accent)" fillOpacity={0.13} stroke="var(--accent)" strokeWidth={1.5} />
      {highlight && (() => { const [x, y] = pt(ATTR_ORDER.indexOf(highlight), R); return <line x1={cx} y1={cy} x2={x} y2={y} stroke={ATTR[highlight].color} strokeWidth={2.5} strokeDasharray="4 3" />; })()}
      {ordered.map((d, i) => { const [x, y] = pt(i, val(d)); return <circle key={d.attribute} cx={x} cy={y} r={3.5} fill={ATTR[d.attribute].color} />; })}
      {ordered.map((d, i) => {
        const [x, y] = pt(i, R + 24);
        const pr = "priority" in d && d.priority ? (d.priority === "focus" ? " · Focus" : d.priority === "dormant" ? " · Dormant" : "") : "";
        return (
          <g key={d.attribute} className="rlabel" role="button" opacity={"priority" in d && d.priority === "dormant" ? 0.45 : 1} tabIndex={onSelect ? 0 : -1} aria-label={`Open ${ATTR[d.attribute].name}`}
            onClick={() => onSelect?.(d.attribute)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onSelect?.(d.attribute); } }}>
            <rect x={x - 46} y={y - 14} width={92} height={28} rx={4} fill="transparent" />
            <text x={x} y={y - 1} textAnchor="middle" fill={ATTR[d.attribute].color} fontSize={11.5} fontWeight={selected === d.attribute || highlight === d.attribute ? 700 : 600}>{ATTR[d.attribute].name}</text>
            <text x={x} y={y + 11} textAnchor="middle" fill="var(--dim)" fontSize={10}>{d.development}{pr}</text>
          </g>
        );
      })}
    </svg>
  );
}

export function LineChart({ series, max = 100, height = 150, label }: { series: { name: string; color: string; points: { x: string; y: number }[] }[]; max?: number; height?: number; label: string }) {
  const w = 560, pl = 30, pb = 22, all = series.flatMap((s) => s.points.map((p) => p.x));
  const xs = Array.from(new Set(all)).sort();
  if (xs.length === 0) return <p className="empty">No history yet. It appears after your first day closes.</p>;
  const X = (x: string) => pl + (xs.length === 1 ? (w - pl - 14) / 2 : (xs.indexOf(x) * (w - pl - 14)) / (xs.length - 1));
  const Y = (v: number) => height - pb - (v / max) * (height - pb - 8);
  const ticks = [0, max / 2, max];
  return (
    <svg className="chart" viewBox={`0 0 ${w} ${height}`} role="img" aria-label={label}>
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
