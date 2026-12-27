/* Two screens and a first mission (ONB-01 to ONB-03). Nothing is asked that the Player might not know yet. */
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, issues } from "../api/client";
import { envelope, setJourneyQuest } from "../api/track";
import type { AttrKey, Me, Priority, Quest, Status } from "../api/types";
import { ATTR_ORDER } from "../api/types";
import { ATTR, Bar, Emblem, Glyph, STRENGTH, STRENGTHS, Seg, Strength, Win, acStyle, useToast } from "../components/ui";
import { Dia, useQuestFlow } from "../flows/QuestFlow";

const WISH: Record<AttrKey, string> = { body: "More energy", mind: "A calmer mind", money: "Feeling secure with money", relationships: "More time with my people",
  work: "Work that feels worth it", learning: "Time for things I love" };
const WEIGHT: Record<Priority, number> = { focus: 1, grow: 0.6, maintain: 0.3, dormant: 0 };
const LIGHT = Object.fromEntries(ATTR_ORDER.map((k) => [k, "maintain"])) as Record<AttrKey, Priority>;

/** Minutes a week per lane; the server uses the same sum (domain/planning.py weekly_targets). */
export function shares(minutes: number, p: Record<AttrKey, Priority>): Record<AttrKey, number> {
  const all = ATTR_ORDER.reduce((t, k) => t + WEIGHT[p[k]], 0);
  return Object.fromEntries(ATTR_ORDER.map((k) => [k, WEIGHT[p[k]] ? Math.max(5, Math.round((minutes * 7 * WEIGHT[p[k]]) / all / 5) * 5) : 0])) as Record<AttrKey, number>;
}

export default function Onboarding({ me, onDone }: { me: Me; onDone: () => Promise<void> }) {
  const [step, setStep] = useState<"hello" | "pick" | "plan">("hello");
  const [prio, setPrio] = useState(LIGHT);
  const [star, setStar] = useState("");
  const [minutes, setMinutes] = useState(20);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const h = useRef<HTMLHeadingElement>(null);
  useEffect(() => { h.current?.focus({ preventScroll: true }); window.scrollTo?.(0, 0); }, [step]);

  const turnUp = (k: AttrKey) => setPrio((p) => { const n = STRENGTHS.indexOf(p[k]); return { ...p, [k]: STRENGTHS[n > 2 ? 1 : n + 1] }; });
  const submit = async () => {
    setBusy(true); setError(null);
    try {
      await api("/onboarding/complete", { method: "POST", body: {
        display_name: me.display_name, timezone: me.timezone, priorities: prio, north_star: star.trim() ? { statement: star.trim() } : null,
        capacity: { weekday_minutes: minutes, weekend_minutes: minutes, wake_time: "07:00", sleep_time: "23:30", preferred_window: "any" } } });
      await onDone();
    } catch (e) { setError(issues(e)); setBusy(false); }
  };

  if (step === "hello") return (
    <main className="hello"><div className="in"><div className="halo" aria-hidden="true" /><Emblem size={150} stage={0} />
      <h1 className="h1" ref={h} tabIndex={-1}>It’s never too late to ascend</h1>
      <p className="lede" style={{ margin: 0 }}>You don’t need to know who you want to be. You’ll find out by doing.</p>
      <button type="button" className="btn primary lg" style={{ minWidth: 200 }} onClick={() => setStep("pick")}>Begin</button></div></main>
  );
  const share = shares(minutes, prio), max = Math.max(...Object.values(share)), even = new Set(Object.values(prio)).size === 1;
  return (
    <main className="center"><div className="card narrow">
      {step === "pick" ? (
        <Win title="Awakening" aside="1 of 2"><div className="winbody stack" style={{ padding: "22px 18px" }}>
          <div className="mono small" style={{ color: "var(--accent)" }}>[System] Welcome, {me.display_name}.</div>
          <h1 className="h1" ref={h} tabIndex={-1}>What would you like more of?</h1>
          <p className="lede" style={{ margin: 0 }}>Everything starts Light. Tap to turn it up, and tap again for more. A guess is fine. You’re only trying it for a week.</p>
          <div className="stack" style={{ gap: 9 }}>{ATTR_ORDER.map((k) => { const n = STRENGTH[prio[k]].level; return (
            <button key={k} type="button" className={`wish ${n > 1 ? "up" : ""}`} style={{ ...acStyle(k), ["--f" as string]: n - 1 }} onClick={() => turnUp(k)} aria-label={`${WISH[k]}, ${ATTR[k].name}, ${STRENGTH[prio[k]].name}`}>
              <Dia k={k} /><span><b>{WISH[k]}</b><small>{ATTR[k].name}</small></span><Strength k={k} p={prio[k]} /></button>); })}</div>
          <div className="field"><label htmlFor="fstar">Who would you like to be? Optional</label>
            <input id="fstar" type="text" maxLength={120} value={star} placeholder="For example: a calmer parent" onChange={(e) => setStar(e.target.value)} /></div>
          <button type="button" className="btn primary lg wide" onClick={() => setStep("plan")}>Continue</button>
          <button type="button" className="btn wide" onClick={() => { setPrio(LIGHT); setStep("plan"); }}>I’m not sure yet</button>
        </div></Win>
      ) : (
        <Win title="Awakening" aside="2 of 2"><div className="winbody stack" style={{ padding: "22px 18px" }}>
          <h1 className="h1" ref={h} tabIndex={-1}>{even ? "A little of everything" : "Your first week"}</h1>
          <div className="field"><span className="label">Minutes that feel easy most days</span>
            <Seg full label="Minutes a day" value={minutes} onChange={setMinutes} options={[10, 20, 30, 45, 60].map((v) => ({ value: v, label: String(v) }))} /></div>
          <div className="field"><span className="label">Roughly how your week shares out</span></div>
          <div className="shares">{[...ATTR_ORDER].sort((a, b) => share[b] - share[a]).map((k) => (
            <div key={k} style={acStyle(k)}><Glyph k={k} size={20} /><span>{ATTR[k].name}</span><span className="m">{share[k]} min</span><Bar fraction={share[k] / max} attr={k} /></div>))}</div>
          <p className="small dim" style={{ margin: 0 }}>{even ? "Each lane gets an equal share. After a week you’ll see what you enjoyed." : "Nothing here is permanent. After a week, turn any lane up or down."}</p>
          {error && <p className="err" role="alert">{error}</p>}
          <button type="button" className="btn primary lg wide" disabled={busy} onClick={submit}>{busy ? "Setting up your week…" : "Start my first mission"}</button>
          <button type="button" className="btn ghost" disabled={busy} onClick={() => setStep("pick")}>Back</button>
        </div></Win>
      )}
    </div></main>
  );
}

/** Straight from the plan into one small real mission. Work & Contribution starts with its short scan instead. */
export function FirstMission({ onOpened }: { onOpened: () => void }) {
  const flow = useQuestFlow();
  const nav = useNavigate();
  const toast = useToast();
  const once = useRef(false);
  useEffect(() => {
    if (once.current) return;
    once.current = true;
    (async () => {
      try {
        const a = (await api<Status>("/status")).activation;
        if (a?.scan?.lane === "work") nav("/scan/work");
        else if (a?.mission) {
          const event = envelope({ event_name: "activation.primary_cta_activated", screen_id: "activation", cta_id: "start_mission", result: "accepted", context: { lane: a.mission.lane } });
          const { quest } = await api<{ quest: Quest }>("/activation/mission", { method: "POST", body: { lane: a.mission.lane, event } });
          setJourneyQuest(quest.id);
          flow.open(quest);
        }
      } catch (e) { toast(issues(e), true); } finally { onOpened(); }
    })();
  }, []);  // eslint-disable-line react-hooks/exhaustive-deps
  return null;
}
