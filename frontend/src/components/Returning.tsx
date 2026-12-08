import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api, issues } from "../api/client";
import { useRefreshAll } from "../api/hooks";
import type { AttrKey, Status } from "../api/types";
import { useQuestFlow } from "../flows/QuestFlow";
import { QuestRow } from "./QuestRow";
import { ATTR, Win, acStyle, fmtDate, fmtTime, useToast } from "./ui";

const days = (n: number) => `${n} day${n === 1 ? "" : "s"}`;

/** Small on purpose: no zero, no "streak lost". A missed day shows one quiet line while it can still be repaired. */
export function StreakLine({ s }: { s: Status["streak"] }) {
  if (s.repair) return <p className="small dim" style={{ margin: 0 }}>Life happens. One small quest today keeps your {days(s.repair)}.</p>;
  if (!s.current) return null;
  return <p className="small dim" style={{ margin: 0 }}>{s.current === 1 && s.longest > 1 ? "Start again: 1 day" : <><span aria-hidden="true">🔥 </span>{days(s.current)} showing up</>}</p>;
}

function useCall() {
  const refresh = useRefreshAll();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const call = async (fn: () => Promise<unknown>, done?: string) => {
    setBusy(true);
    try { await fn(); if (done) toast(done); } catch (e) { toast(issues(e), true); } finally { refresh(); setBusy(false); }
  };
  return { busy, call };
}

export function BreakBanner({ b }: { b: NonNullable<Status["break"]> }) {
  const { busy, call } = useCall();
  return (
    <div className="banner row">
      <span><b>You're on a break</b>{b.ends_on ? ` until ${fmtDate(b.ends_on)}` : ""}. Nothing is planned, and your streak holds.</span><span className="spacer" />
      <button type="button" className="btn sm" disabled={busy} onClick={() => call(() => api("/break", { method: "DELETE" }), "Welcome back.")}>I'm back</button>
    </div>
  );
}

export function TakeBreak({ current }: { current: Status["break"] }) {
  const { busy, call } = useCall();
  const [length, setLength] = useState("7");
  if (current) return <BreakBanner b={current} />;
  return <>
    <p className="small dim" style={{ margin: 0 }}>Rest plans, no prompts or calls. Your streak holds, and you can come back any time.</p>
    <div className="row">
      <select aria-label="Break length" value={length} onChange={(e) => setLength(e.target.value)} style={{ width: "auto" }}>
        <option value="3">3 days</option><option value="7">1 week</option><option value="14">2 weeks</option><option value="28">4 weeks</option><option value="">Until I'm back</option>
      </select>
      <button type="button" className="btn" disabled={busy} onClick={() => call(() => api("/break", { method: "PUT", body: { days: length ? Number(length) : null } }), "Enjoy your break.")}>Take a break</button>
    </div>
  </>;
}

export function WelcomeBack({ w }: { w: NonNullable<Status["welcome_back"]> }) {
  const { busy, call } = useCall();
  const flow = useQuestFlow();
  return (
    <Win title="Welcome back">
      <div className="winbody"><p style={{ margin: 0 }}>{w.quest ? `Here's one small thing. Even ${w.quest.minimum_minutes} minutes is a start.` : "Pick one small thing to start."}</p></div>
      {w.quest && <div className="qlist"><QuestRow q={w.quest} /></div>}
      <div className="winbody row">
        {!w.quest && <button type="button" className="btn primary" onClick={() => flow.create()}>Add a small quest</button>}
        <button type="button" className="btn ghost sm" disabled={busy} onClick={() => call(() => api("/insights/welcome_back/dismiss", { method: "POST" }))}>Show me everything</button>
      </div>
    </Win>
  );
}

interface Tomorrow { date: string; kept: boolean; options: { ref: string; title: string; attribute: AttrKey; minutes: number; start_at: string | null }[] }

export function TomorrowCard() {
  const t = useQuery({ queryKey: ["tomorrow"], queryFn: () => api<Tomorrow>("/plan/tomorrow") });
  const { busy, call } = useCall();
  const [pick, setPick] = useState(0);
  const options = t.data?.options;
  if (!options?.length) return null;   // nothing to offer, or it couldn't load: Today works without it
  const o = options[pick % options.length];
  return (
    <Win title="Tomorrow" attr={o.attribute}>
      <div className="winbody row" style={acStyle(o.attribute)}>
        <span aria-live="polite"><b>{o.title}</b><span className="small dim"> · {o.minutes} min{o.start_at ? ` · ${fmtTime(o.start_at)}` : ""} · {ATTR[o.attribute].name}</span></span><span className="spacer" />
        {t.data!.kept ? <span className="small dim">Kept for tomorrow ✓</span> : <>
          {options.length > 1 && <button type="button" className="btn ghost sm" disabled={busy} onClick={() => setPick(pick + 1)}>Swap</button>}
          <button type="button" className="btn sm" disabled={busy} onClick={() => call(() => api("/plan/tomorrow", { method: "PUT", body: { ref: o.ref } }))}>Keep</button></>}
      </div>
    </Win>
  );
}
