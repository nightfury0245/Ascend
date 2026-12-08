import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, issues } from "../api/client";
import { useRefreshAll, useStatus } from "../api/hooks";
import type { Plan, PlanItem, ScanCta, Status } from "../api/types";
import { ActivationRail, ScanCard } from "../components/ActivationRail";
import { BreakBanner, StreakLine, TomorrowCard, WelcomeBack } from "../components/Returning";
import { QuestRow } from "../components/QuestRow";
import { DailyPracticeCard } from "./Practice";
import { useQuestFlow } from "../flows/QuestFlow";
import { ATTR, Bar, Glyph, Radar, Seg, Typewriter, Win, acStyle, fmtDate, fmtTime, todayLocal, useToast } from "../components/ui";

export const MODE_LABEL: Record<string, string> = { normal: "Normal day", low_energy: "Low-energy day", minimum: "Minimum day", recovery: "Recovery", rest: "Rest day" };
const ROLE_LABEL: Record<string, string> = { core: "Core", optional: "If you have time", minimum_option: "Minimum options", exploration: "Exploration" };

function greeting(s: Status): string {
  if (s.activation) return s.activation.quest?.status === "done" ? "[System] Act I cleared. What comes next is your call." : `[System] Welcome, ${s.player.name}. One small real step to begin.`;
  if (s.break) return `[System] Enjoy your break, ${s.player.name}.`;
  if (s.welcome_back) return `[System] Good to see you, ${s.player.name}.`;
  const p = s.today;
  const core = p.items.filter((i) => i.role === "core");
  const left = core.filter((i) => !["done", "skipped", "cancelled"].includes(i.quest.status)).length;
  if (p.mode === "rest") return `[System] Rest day. Nothing is required of you today, ${s.player.name}.`;
  if (p.daily_clear) return "[System] Daily quests cleared. Anything more is a bonus.";
  if (p.mode === "recovery") return "[System] Recovery mode. Small steps rebuild momentum; nothing is lost.";
  if (core.length === 0) return "[System] No core quests today. Add one, or enjoy the space.";
  return `[System] ${left} core quest${left === 1 ? "" : "s"} remaining. ${p.focus_minutes_planned} focus minutes planned.`;
}

export default function StatusPage() {
  const status = useStatus();
  if (status.isLoading) return <div className="loading">[System] Loading status…</div>;
  if (status.error || !status.data) return <div className="banner warn" role="alert">{issues(status.error)} <button className="btn sm" onClick={() => status.refetch()}>Retry</button></div>;
  const s = status.data;
  // one scan card at a time: the first unscanned Focus lane (a second lane appears once the first route exists)
  const nextScan = (s.scans ?? []).find((x) => x.focus && (x.status === "new" || x.status === "draft")) ?? null;
  return (
    <>
      <div className="topbar">
        <span className="daystamp">{new Date().toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" }).toUpperCase()}</span>
        <Typewriter text={greeting(s)} />
      </div>
      {!s.activation && <div className="mstrip" aria-label="Player summary">
        <div className="lvl" style={{ width: 48, height: 48 }}><small>LV</small><b style={{ fontSize: 20 }}>{s.player.level}</b></div>
        <div style={{ flex: 1 }}><div className="row" style={{ justifyContent: "space-between" }}><b>{s.player.name}</b><span className="rank" style={{ fontSize: 15 }}>{s.player.rank}</span></div>
          <Bar fraction={s.player.xp.into_level / Math.max(1, s.player.xp.for_next)} /></div>
      </div>}
      {s.north_star && !s.activation?.scan && (
        <Link className="northstar" to="/player#north-star" aria-label="North Star. Edit in Player">
          <span className="l">North Star</span><span className="t">{s.north_star.statement}</span>
          <span className="v">{s.north_star.values.map((v) => <span key={v}>{v}</span>)}</span>
        </Link>
      )}
      <div className={s.activation?.scan ? "activation-scan-home" : `grid-status${s.activation ? " activation-home" : ""}`}>
        {s.activation && <PlayerWindow s={s} nextScan={s.activation.scan ?? nextScan} />}
        <div className="stack">
          {s.planning_notice && <PlanningNotice />}
          {s.activation ? <ActivationRail a={s.activation} nextScan={nextScan} scanOnHome /> : <>{s.break && <BreakBanner b={s.break} />}<StreakLine s={s.streak} /><ActiveBanner s={s} /><Notices s={s} /></>}
          {s.welcome_back ? <WelcomeBack w={s.welcome_back} /> : !s.activation?.scan && !s.break && <Today plan={s.today} />}
          {s.tomorrow_ready && <TomorrowCard />}
          <DailyPracticeCard />
          {!s.activation && s.recent_changes.length > 0 && (
            <Win title="What changed" aside={<Link to="/chronicle/log">System log</Link>}>
              <div className="winbody tight log">
                {s.recent_changes.map((l) => (
                  <div className="logi" key={l.id} style={acStyle(l.attribute)}>
                    <div className="tiny faint mono">{fmtDate(l.at)}</div>
                    <div><div className="what">{l.title}</div>{l.change && <div className="chg">{l.change}</div>}
                      {l.reasons.length > 0 && <ul>{l.reasons.map((r, i) => <li key={i}>{r}</li>)}</ul>}</div>
                  </div>))}
              </div>
            </Win>
          )}
        </div>
        {!s.activation && <div className="stack">
          <PlayerWindow s={s} nextScan={nextScan} />
          {s.recent_achievements.length > 0 && (
            <Win title="Achievements" aside={<Link to="/chronicle/achievements">All</Link>}>
              <div className="winbody tight stack" style={{ gap: 8 }}>
                {s.recent_achievements.slice(0, 3).map((a) => <div key={a.code}><b className="small">{a.title}</b><div className="tiny dim">{a.description}</div></div>)}
              </div>
            </Win>
          )}
        </div>}
      </div>
    </>
  );
}

function ActiveBanner({ s }: { s: Status }) {
  const flow = useQuestFlow();
  if (!s.active_quests.length) return null;
  const q = s.active_quests[0];
  return (
    <div className="banner row" style={acStyle(q.attribute)}>
      <span><b>{q.status === "paused" ? "Paused" : "In progress"}:</b> {q.title}</span><span className="spacer" />
      <button type="button" className="btn primary sm" onClick={() => flow.focus(q)}>{q.status === "paused" ? "Resume" : "Open"}</button>
    </div>
  );
}

/** One account-level notice about planning data; sensitive sources (CV, health) get their own notice where supplied. */
function PlanningNotice() {
  const refresh = useRefreshAll();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const dismiss = async () => {
    setBusy(true);
    try { await api("/me", { method: "PATCH", body: { planning_notice_seen: true } }); refresh(); }
    catch (e) { toast(issues(e), true); } finally { setBusy(false); }
  };
  return (
    <div className="banner" role="region" aria-label="How your answers are used">
      <b>How your answers are used.</b> The answers you give here (like what you want from your career) build and revise
      your routes, with help from the AI Director. Structured Workout answers are not sent to it; keep health details out of Career notes. You can turn AI use off in
      <Link to="/player#planning"> Settings</Link>.
      <div className="row" style={{ marginTop: 8 }}><button type="button" className="btn sm" disabled={busy} onClick={dismiss}>Got it</button></div>
    </div>
  );
}

function Notices({ s }: { s: Status }) {
  const refresh = useRefreshAll();
  const toast = useToast();
  const flow = useQuestFlow();
  const nav = useNavigate();
  if (!s.system_messages.length) return null;
  const dismiss = async (key: string) => { try { await api(`/insights/${encodeURIComponent(key)}/dismiss`, { method: "POST" }); refresh(); } catch (e) { toast(issues(e), true); } };
  const dormant = async (k: string) => { try { await api(`/attributes/${k}`, { method: "PATCH", body: { priority: "dormant" } }); toast(`${ATTR[k as keyof typeof ATTR].name} is now Dormant. No quests, no nudges.`); refresh(); } catch (e) { toast(issues(e), true); } };
  return (
    <div className="stack" style={{ gap: 10 }}>
      {s.system_messages.map((m) => (
        <div className="banner warn" key={m.key} style={acStyle(m.attribute)}>
          <b>[System] {m.title}</b>
          <div className="small dim" style={{ marginTop: 2 }}>{m.text}</div>
          {m.recommendation && <div className="small" style={{ marginTop: 4 }}>{m.recommendation}</div>}
          <div className="row" style={{ marginTop: 10 }}>
            {m.attribute && <button type="button" className="btn sm" onClick={() => flow.create({ attribute: m.attribute! })}>Add a quest</button>}
            {m.code === "neglected_attribute" && m.attribute && <button type="button" className="btn ghost sm" onClick={() => dormant(m.attribute!)}>Set Dormant</button>}
            {m.code === "over_capacity" && <button type="button" className="btn sm" onClick={() => nav("/player#capacity")}>Adjust capacity</button>}
            <button type="button" className="btn ghost sm" onClick={() => dismiss(m.key)}>Dismiss</button>
          </div>
        </div>
      ))}
    </div>
  );
}

function Today({ plan }: { plan: Plan }) {
  const refresh = useRefreshAll();
  const toast = useToast();
  const flow = useQuestFlow();
  const [energy, setEnergy] = useState<"low" | "medium" | "high" | null>(null);
  const [minutes, setMinutes] = useState<string>("");
  const [busy, setBusy] = useState(false);
  const checkin = async (mode?: "minimum" | "rest") => {
    setBusy(true);
    try {
      await api("/checkin", { method: "POST", body: { energy: energy ?? (mode ? "low" : "medium"), focus_minutes: minutes === "" ? null : Number(minutes), mode: mode ?? null } });
      toast(mode === "rest" ? "Rest day set. Recovery is part of the plan." : "Today's plan has been rebuilt around your check-in.");
      refresh();
    } catch (e) { toast(issues(e), true); } finally { setBusy(false); }
  };
  const groups: Record<string, PlanItem[]> = {};
  plan.items.forEach((i) => { (groups[i.role] ??= []).push(i); });
  const doneMin = plan.items.filter((i) => i.quest.status === "done").reduce((a, i) => a + (i.quest.actual_minutes ?? i.minutes), 0);
  const coreMin = (groups.core ?? []).filter((i) => i.quest.status !== "done").reduce((a, i) => a + i.minutes, 0);
  const optMin = (groups.optional ?? []).filter((i) => i.quest.status !== "done").reduce((a, i) => a + i.minutes, 0);
  const budget = Math.max(1, plan.budget_minutes, doneMin + coreMin + optMin);
  const pct = (n: number) => `${(n / budget) * 100}%`;
  return (
    <Win title="Today" aside={<span>{MODE_LABEL[plan.mode] ?? plan.mode}{plan.recovery_until && plan.mode === "recovery" ? ` · until ${fmtDate(plan.recovery_until)}` : ""}</span>}>
      <div className="winbody stack" style={{ gap: 10, paddingBottom: 6 }}>
        <div className="row">
          <span className="small dim">How's your energy?</span>
          <Seg label="Energy" value={energy} onChange={setEnergy} options={[{ value: "low", label: "Low" }, { value: "medium", label: "Okay" }, { value: "high", label: "High" }]} />
          <input type="number" aria-label="Focus minutes available today" placeholder="Minutes" min={0} max={600} value={minutes} onChange={(e) => setMinutes(e.target.value)} style={{ width: 100 }} />
          <button type="button" className="btn sm" disabled={busy || (!energy && minutes === "")} onClick={() => checkin()}>Replan</button>
          <span className="spacer" />
          <button type="button" className="btn ghost sm" disabled={busy} onClick={() => checkin("minimum")}>Minimum day</button>
          <button type="button" className="btn ghost sm" disabled={busy} onClick={() => checkin("rest")}>Rest day</button>
        </div>
        {plan.mode !== "rest" && (
          <div>
            <div className="budget" role="img" aria-label={`${doneMin} minutes done, ${coreMin} core and ${optMin} optional minutes left, of ${plan.budget_minutes} available`}>
              <i className="d" style={{ width: pct(doneMin) }} /><i className="c" style={{ width: pct(coreMin) }} /><i className="b" style={{ width: pct(optMin) }} />
            </div>
            <div className="legend"><span style={{ ["--c" as string]: "var(--good)" }}>Done {doneMin}m</span><span>Core {coreMin}m</span>
              <span style={{ ["--c" as string]: "var(--accent2)" }}>Optional {optMin}m</span><span className="faint">Capacity {plan.budget_minutes}m</span></div>
          </div>
        )}
      </div>
      {plan.items.length === 0 && (
        <div className="winbody"><p className="empty" style={{ margin: 0 }}>{plan.mode === "rest" ? "Nothing scheduled. Rest well; rest days never break your streak." : "Nothing planned yet."}</p></div>
      )}
      {(["core", "minimum_option", "optional", "exploration"] as const).filter((r) => groups[r]?.length).map((r) => (
        <div key={r}>
          <div className="groupl">{ROLE_LABEL[r]}</div>
          <div className="qlist">
            {groups[r].map((i) => <QuestRow key={i.id} q={i.quest} start={fmtTime(i.start_at)} sealed={r === "exploration" && !plan.daily_clear}
              reveal={r === "exploration" && plan.daily_clear} note={i.protected_block ? `In ${i.protected_block}` : i.trimmed ? "Trimmed to fit" : undefined} />)}
          </div>
        </div>
      ))}
      <div className="winbody" style={{ paddingTop: 8 }}>
        {(plan.notes.length > 0 || plan.deferred.length > 0) && (
          <ul className="notes" aria-label="Why the plan looks like this">
            {plan.notes.map((n, i) => <li key={i}>{n}</li>)}
            {plan.deferred.slice(0, 4).map((d, i) => <li key={`d${i}`}>Deferred “{d.title}”: {d.reason}</li>)}
          </ul>
        )}
        <div className="row" style={{ marginTop: 12 }}>
          <button type="button" className="btn sm" onClick={() => flow.create({ scheduled_date: todayLocal() })}>Add quest</button>
          <button type="button" className="btn ghost sm" disabled={busy} onClick={async () => {
            setBusy(true);
            try { await api("/plan/today/generate", { method: "POST" }); refresh(); toast("Plan regenerated."); } catch (e) { toast(issues(e), true); } finally { setBusy(false); }
          }}>Regenerate plan</button>
        </div>
      </div>
    </Win>
  );
}

function PlayerWindow({ s, nextScan }: { s: Status; nextScan: ScanCta | null }) {
  const nav = useNavigate();
  const p = s.player;
  const focusLane = s.activation ? (s.activation.quest?.attribute ?? s.activation.scan?.lane ?? s.activation.mission?.lane ?? null) : null;
  return (
    <Win title="Player" aside={<Link to="/attributes">Attributes</Link>}>
      <div className="winbody stack">
        <div className="ident">
          <div className="lvl"><small>LEVEL</small><b>{p.level}</b></div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div className="row" style={{ justifyContent: "space-between" }}><b style={{ fontSize: 17 }}>{p.name}</b><span className="rank" aria-label={`Rank ${p.rank}`}>{p.rank}</span></div>
            <div className="tiny dim">{p.title}</div>
            <Bar fraction={p.xp.into_level / Math.max(1, p.xp.for_next)} />
            <div className="tiny faint num" style={{ marginTop: 4 }}>{p.xp.into_level} / {p.xp.for_next} XP to level {p.level + 1}</div>
          </div>
        </div>
        <Radar data={s.radar} onSelect={(k) => nav(`/attributes/${k}`)} highlight={focusLane} />
        {s.activation && focusLane && <p className="tiny dim" style={{ margin: 0 }}>
          {s.activation.quest || s.activation.mission && !s.activation.scan ? "Your first mission builds" : "Your first step opens"} <b>{ATTR[focusLane].name}</b>. {s.activation.lane_note}</p>}
        {nextScan && <ScanCard s={nextScan} screen="status" />}
        <div className="alist">
          {s.attributes.map((a) => (
            <Link key={a.key} className="arow" to={`/attributes/${a.key}`} style={acStyle(a.key)}>
              <Glyph k={a.key} />
              <span className="nb"><span className="n">{a.name}</span>
                <span className="p">{a.priority === "focus" ? "Focus" : a.priority === "dormant" ? "Dormant" : a.priority === "maintain" ? "Maintain" : "Grow"}{a.neglected ? " · quiet" : ""}</span></span>
              <span className="spacer" />
              <span className="lv">Lv {a.level}</span>
              <span className="s" aria-label={`Development ${a.development}`}>{a.development}</span>
            </Link>
          ))}
        </div>
        {p.next_rank.rank && (
          <div>
            <div className="tiny dim">Toward rank {p.next_rank.rank}</div>
            {p.next_rank.requirements.map((r) => (
              <div key={r.label} className="xpline"><span>{r.label}</span><b className={r.have >= r.need ? "" : "dim"}>{Math.min(r.have, r.need)}/{r.need}</b></div>
            ))}
          </div>
        )}
        {s.next_unlock && (
          <Link to={`/attributes/${s.next_unlock.attribute}?skill=${s.next_unlock.skill_id}`} className="banner" style={{ ...acStyle(s.next_unlock.attribute), textDecoration: "none", color: "inherit", display: "block" }}>
            <span className="tiny dim">Next unlock</span><br />
            <b>{s.next_unlock.skill} → {s.next_unlock.target}</b>
            <Bar fraction={s.next_unlock.fraction} attr={s.next_unlock.attribute} />
            <div className="tiny dim" style={{ marginTop: 4 }}>{s.next_unlock.rule} ({s.next_unlock.have}/{s.next_unlock.need})</div>
          </Link>
        )}
      </div>
    </Win>
  );
}
