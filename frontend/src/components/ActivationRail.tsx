/* Act I: one obvious first step, an honest receipt, then the player's own next choice.
   See docs/vision/FIRST_SESSION_ACTIVATION.md and ACTIVATION_CORRECTION_2026-11-10.md (setup is not progress).
   Events are named interactions only (api/track.ts). */
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, issues } from "../api/client";
import { useRefreshAll } from "../api/hooks";
import { envelope, setJourneyQuest, track } from "../api/track";
import type { Activation, Mission, Quest, ScanCta } from "../api/types";
import { useQuestFlow } from "../flows/QuestFlow";
import { Glyph, acStyle, cap, useToast } from "./ui";

const ACTIVE = ["planned", "in_progress", "paused"];

/** The one prominent card that opens a scan. Opening a scan starts no quest and no timer. */
export function ScanCard({ s, screen }: { s: ScanCta; screen: "status" | "activation" }) {
  const nav = useNavigate();
  const open = () => {
    void track({ event_name: "setup.scan_opened", screen_id: screen, cta_id: s.lane === "career" ? "scan_career" : "scan_body",
      result: "accepted", context: { lane: s.lane } });
    nav(`/scan/${s.lane}`);
  };
  return (
    <button type="button" className="scan-cta" style={acStyle(s.lane)} onClick={open}>
      <span className="glyph" aria-hidden="true"><Glyph k={s.lane} size={22} /></span>
      <span className="scan-cta-text"><b>{s.title}{s.status === "draft" ? " (continue)" : ""}</b><span>{s.promise}</span></span>
      <span className="scan-cta-go" aria-hidden="true">→</span>
    </button>
  );
}

export function ActivationRail({ a, nextScan, scanOnHome = false }: { a: Activation; nextScan?: ScanCta | null; scanOnHome?: boolean }) {
  const q = a.quest;
  setJourneyQuest(q?.id ?? null);
  const seen = useRef(false);
  const lane = a.scan?.lane ?? a.mission?.lane;
  useEffect(() => {
    if (seen.current || !lane) return;
    seen.current = true;
    const ctx = { lane };
    if (a.stage === "initialized") void track({ event_name: "activation.landing_viewed", screen_id: "status", context: ctx });
    if (["initialized", "activation_landing_seen"].includes(a.stage))
      void track({ event_name: "activation.primary_cta_impressed", screen_id: "status",
        cta_id: a.scan ? (a.scan.lane === "career" ? "scan_career" : "scan_body") : "start_mission", context: ctx });
  }, [a.stage, lane, a.scan]);

  if (q && q.status === "done") return <Receipt a={a} q={q} nextScan={scanOnHome ? null : nextScan} />;
  if (scanOnHome && a.scan && !q) return null;
  return <MissionCard a={a} />;
}

function MissionCard({ a }: { a: Activation }) {
  const flow = useQuestFlow();
  const refresh = useRefreshAll();
  const toast = useToast();
  const q = a.quest && ACTIVE.includes(a.quest.status) ? a.quest : null;
  const all = [a.mission, ...a.alternatives].filter((x): x is Mission => !!x);
  const scanFirst = !!a.scan && !q;
  const [lane, setLane] = useState<string | null>(scanFirst ? null : a.mission?.lane ?? null);
  const [choosing, setChoosing] = useState(false);
  const [leaving, setLeaving] = useState(false);
  const [busy, setBusy] = useState(false);
  const m: Mission | null = lane ? all.find((x) => x.lane === lane) ?? null : null;
  const sameQuest = q && m && q.attribute === m.lane ? q : null;
  const setAside = a.quest && !ACTIVE.includes(a.quest.status) && a.quest.status !== "done";

  const begin = async () => {
    if (!m) return;
    setBusy(true);
    try {
      let quest: Quest | null = sameQuest;
      if (!quest) {
        const alt = !!a.scan || m.lane !== a.mission?.lane;
        const event = envelope({ event_name: alt ? "activation.alternative_selected" : "activation.primary_cta_activated", screen_id: "activation",
          cta_id: alt ? "choose_alternative" : "start_mission", result: "accepted", reason_code: alt ? "different_lane" : undefined, context: { lane: m.lane } });
        quest = (await api<{ quest: Quest }>("/activation/mission", { method: "POST", body: { lane: m.lane, event } })).quest;
      }
      setJourneyQuest(quest.id);
      if (quest.status !== "in_progress") quest = await api<Quest>(`/quests/${quest.id}/start`, { method: "POST" });
      void track({ event_name: "quest.started", screen_id: "activation", result: "accepted", subject_type: "quest", subject_id: quest.id, context: { lane: m.lane } });
      refresh();
      flow.focus(quest);
    } catch (e) {
      toast(issues(e), true);
      void track({ event_name: "ui.error_presented", screen_id: "activation", result: "error", reason_code: "server" });
    } finally { setBusy(false); }
  };
  const leave = async (reason: "know_the_app" | "not_today") => {
    await track({ event_name: "activation.exited", screen_id: "activation", cta_id: "exit_tutorial", result: "dismissed", reason_code: reason });
    refresh();
  };
  const others = all.filter((x) => x.lane !== m?.lane);

  return (
    <section className="win act1" style={acStyle(m?.lane ?? a.scan?.lane ?? "career")} aria-labelledby="act1-title">
      <div className="winhead"><span className="gem" /><h2>Act I · First footing</h2><span className="aside">one real step</span></div>
      <div className="winbody stack">
        {setAside && <div className="banner">You set that one aside. No penalty. Pick a first step when you're ready.</div>}
        {m ? (
          <>
            <div className="row" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
              <Glyph k={m.lane} size={26} />
              <div>
                <div className="tiny dim">{m.lane_name} lane{a.focus_lanes.includes(m.lane) ? " · your focus" : ""}</div>
                <h3 className="h2" id="act1-title" style={{ margin: "2px 0 0" }}>{m.title}</h3>
              </div>
            </div>
            <p className="small" style={{ margin: 0 }}>{m.description}</p>
            <dl className="act1-facts">
              <dt>Why now</dt><dd>{m.why}</dd>
              <dt>Time</dt><dd>About {m.minutes} min. Finish when the completion criteria are met.</dd>
              <dt>Counts when</dt><dd>{m.criteria.join(" · ")}</dd>
              <dt>Too much today?</dt><dd>{m.fallback} Record it as a partial clear.</dd>
              <dt>Next</dt><dd>{a.next_note}</dd>
            </dl>
          </>
        ) : a.scan && (
          <>
            <h3 className="h2" id="act1-title" style={{ margin: 0 }}>Start with your {a.scan.lane === "career" ? "Career" : "Workout"} focus</h3>
            <p className="small" style={{ margin: 0 }}>One short scan, then your first real mission. Scanning earns nothing by itself; the mission does.</p>
            <ScanCard s={a.scan} screen="activation" />
          </>
        )}
        <div className="row">
          {m && (
            <button type="button" className="btn primary lg" onClick={begin} disabled={busy}>
              {sameQuest ? (sameQuest.status === "paused" ? "Resume mission" : "Continue mission") : "Start this mission"}
            </button>
          )}
          {(others.length > 0 || (a.scan && m)) && (
            <button type="button" className="btn" aria-expanded={choosing} onClick={() => setChoosing(!choosing)}>
              {m ? "Choose a different first step" : "Or start with a quick mission"}</button>
          )}
          <span className="spacer" />
          <button type="button" className="btn ghost sm" onClick={() => setLeaving(!leaving)} aria-expanded={leaving}>Skip the tour</button>
        </div>
        {choosing && (
          <div className="stack" style={{ gap: 6 }} role="group" aria-label="Other first steps">
            {a.scan && m && !q && <ScanCard s={a.scan} screen="activation" />}
            {others.map((x) => (
              <button key={x.lane} type="button" className="q" style={acStyle(x.lane)} onClick={() => { setLane(x.lane); setChoosing(false); }}>
                <span className="glyph" aria-hidden="true"><Glyph k={x.lane} size={14} /></span>
                <div><div className="t">{x.title}</div><div className="meta"><span>{x.lane_name}</span><span>{x.minutes} min</span></div></div>
                <div className="r"><b>Use this</b></div>
              </button>
            ))}
          </div>
        )}
        {leaving && (
          <div className="banner" role="group" aria-label="Skip the tour">
            <div className="small">Skip Act I? Your quests and progress stay, and you can add quests any time from Quests.</div>
            <div className="row" style={{ marginTop: 8 }}>
              <button type="button" className="btn sm" onClick={() => leave("know_the_app")}>Skip, I know my way</button>
              <button type="button" className="btn sm" onClick={() => leave("not_today")}>Not today</button>
              <button type="button" className="btn ghost sm" onClick={() => setLeaving(false)}>Keep going</button>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}

function Receipt({ a, q, nextScan }: { a: Activation; q: Quest; nextScan?: ScanCta | null }) {
  const refresh = useRefreshAll();
  const toast = useToast();
  const [target, setTarget] = useState("");
  const [busy, setBusy] = useState(false);
  const sent = useRef(false);
  const laneName = a.mission?.lane === q.attribute ? a.mission.lane_name : cap(q.attribute);
  useEffect(() => {
    if (sent.current || a.stage !== "outcome_recorded") return;
    sent.current = true;
    void track({ event_name: "reward.receipt_viewed", screen_id: "activation", subject_type: "quest", subject_id: q.id, context: { lane: q.attribute } });
  }, [a.stage, q.id, q.attribute]);

  const run = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    try { await fn(); refresh(); } catch (e) { toast(issues(e), true); } finally { setBusy(false); }
  };
  const next = (m: Mission) => run(() => api("/activation/mission", { method: "POST", body: { lane: m.lane, event: envelope({
    event_name: "activation.primary_cta_activated", screen_id: "activation", cta_id: "next_mission", result: "accepted", context: { lane: m.lane } }) } }));
  const saveTarget = () => run(async () => {
    await api("/goals", { method: "POST", body: { title: target.trim(), attribute: q.attribute } });
    await track({ event_name: "activation.target_saved", screen_id: "activation", cta_id: "save_target", result: "accepted", context: { lane: q.attribute } });
    toast("Target saved. The planner will use it.");
  });
  const finish = () => run(() => track({ event_name: "activation.target_skipped", screen_id: "activation", cta_id: "skip_target", result: "declined" }));
  const real = q.outcome === "cleared" || q.outcome === "partial";
  const net = q.xp_awarded + (q.xp_correction?.amount ?? 0);

  return (
    <section className="win act1" style={acStyle(q.attribute)} aria-labelledby="act1-receipt">
      <div className="winhead"><span className="gem" /><h2 id="act1-receipt">{real && !q.xp_correction ? "Act I cleared" : "Act I · receipt"}</h2><span className="aside">receipt</span></div>
      <div className="winbody stack">
        {q.xp_correction ? (
          <div className="banner warn" role="status">
            <b>Correction:</b> “{q.title}” was a setup step, and it was rewarded in error. Its {q.xp_awarded} XP is offset
            ({q.xp_correction.amount} XP) and no longer counts toward your level or your {laneName} lane. Nothing was deleted;
            the correction is in your XP ledger.
          </div>
        ) : real ? (
          <div className="banner good">
            <b>{q.title}</b>: {cap(q.outcome ?? "cleared").replace("_", " ")}. <b>+{net} XP</b> for the quest.
            <div className="small" style={{ marginTop: 4 }}>Your {laneName} lane has its first real evidence. That's the only way lanes grow here.</div>
          </div>
        ) : (
          <div className="banner">
            <b>{q.title}</b>: not cleared, recorded honestly. No XP, and your {laneName} lane is unchanged: only real progress moves it.
            Try the smaller version next time; it still counts.
          </div>
        )}
        <div className="small dim">What next? Your choice, no pressure.</div>
        {nextScan && <ScanCard s={nextScan} screen="activation" />}
        {a.next_mission && (
          <button type="button" className="q" style={acStyle(a.next_mission.lane)} disabled={busy} onClick={() => next(a.next_mission!)}>
            <span className="glyph" aria-hidden="true"><Glyph k={a.next_mission.lane} size={14} /></span>
            <div><div className="t">Add to today: {a.next_mission.title}</div>
              <div className="meta"><span>{a.next_mission.lane_name}</span><span>{a.next_mission.minutes} min</span></div></div>
            <div className="r"><b>Add</b></div>
          </button>
        )}
        <form className="row" onSubmit={(e) => { e.preventDefault(); if (target.trim().length >= 3) void saveTarget(); }}>
          <input type="text" aria-label={`A target for ${laneName} this month (optional)`} placeholder={`Optional: one thing ${laneName} should get you this month`}
            value={target} maxLength={160} onChange={(e) => setTarget(e.target.value)} style={{ flex: 1, minWidth: 200 }} />
          <button type="submit" className="btn" disabled={busy || target.trim().length < 3}>Save target</button>
        </form>
        <div><button type="button" className="btn ghost sm" disabled={busy} onClick={finish}>Done, show my dashboard</button></div>
      </div>
    </section>
  );
}
