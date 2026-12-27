/* The way to one goal: its steps, when it could arrive at three paces, and the next small step (PATH-01). */
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError, api, issues } from "../api/client";
import { useGoals, useQuests, useRefreshAll } from "../api/hooks";
import type { DateRange, Goal, GoalPath, Pace } from "../api/types";
import { GoalForm } from "../components/GoalForm";
import { QuestRow } from "../components/QuestRow";
import { useQuestFlow } from "../flows/QuestFlow";
import { ATTR, Glyph, Seg, Win, acStyle, rangeLabel, useToast } from "../components/ui";

const at = (iso: string) => new Date(iso + "T12:00:00").getTime();

export default function PathPage() {
  const { id = "" } = useParams();
  const refresh = useRefreshAll();
  const toast = useToast();
  const flow = useQuestFlow();
  const path = useQuery({ queryKey: ["path", id], queryFn: () => api<GoalPath>(`/goals/${id}/path`) });
  const goal = useGoals().data?.find((g) => g.id === id);
  const [editing, setEditing] = useState(false);
  const [step, setStep] = useState("");
  if (!path.data || !goal) return path.error ? <div className="banner warn" role="alert">{issues(path.error)}</div> : <div className="loading">Loading…</div>;
  const p = path.data, k = p.attribute, lane = ATTR[k], pace = p.paces.find((x) => x.key === p.pace)!;
  const call = async (fn: () => Promise<unknown>, done?: string) => { try { await fn(); if (done) toast(done); } catch (e) { toast(e instanceof ApiError && e.code === "version_conflict" ? "This goal changed on another device. Here’s the latest." : issues(e), true); } finally { refresh(); } };
  const put = (body: object, done?: string) => call(() => api(`/goals/${id}/path`, { method: "PUT", body }), done);
  const status = (s: string, done: string) => call(() => api(`/goals/${id}/status`, { method: "POST", body: { status: s }, ifMatch: goal.version }), done);
  const next = p.next_step, first = p.milestones.findIndex((m) => !m.done), end = Math.max(Date.now(), ...p.paces.map((x) => x.range ? at(x.range.to) : 0));
  const pos = (iso: string) => Math.max(0, Math.min(100, ((at(iso) - Date.now()) / Math.max(1, end - Date.now())) * 100));
  if (editing) return <div style={{ maxWidth: 640 }}><GoalForm goal={goal} onCancel={() => setEditing(false)} onDone={() => { setEditing(false); refresh(); }} /></div>;
  return (
    <div style={acStyle(k)}>
      <nav className="tabs" style={{ marginTop: 0 }} aria-label="Back"><Link to="/quests/main">‹ Main quests</Link></nav>
      <div className="grid-side">
        <div className="stack">
          <section className="win ahead"><div className="winbody stack">
            <div className="row small" style={{ color: lane.color }}><Glyph k={k} />{lane.name}</div>
            <h1 className="h1">{p.title}</h1>
            {goal.why && <p style={{ margin: 0 }}>{goal.why}</p>}
            {p.status === "completed" ? <p style={{ margin: 0, color: "var(--good)" }}>Complete. This one is yours.</p>
              : p.status !== "active" ? <div><button type="button" className="btn primary lg" onClick={() => status("active", "Active again.")}>Make it active</button></div>
                : !p.on_path ? <><p className="small dim" style={{ margin: 0 }}>Ascend maps dates for one goal at a time, so your week isn’t split too thin.</p>
                  <div><button type="button" className="btn primary lg" onClick={() => put({ on_path: true }, "This is your path now.")}>Make this my path</button></div></>
                  : p.range ? <div><div className="row" style={{ gap: 8 }}>{p.first_guess && <span className="tag">First guess</span>}<span className="tiny dim">{p.first_guess ? "Somewhere between" : "Most likely between"}</span></div>
                    <div className="h2" style={{ color: lane.color, fontSize: 25 }}>{rangeLabel(p.range)}</div>
                    <p className="small dim" style={{ margin: "6px 0 0" }}>{p.first_guess ? "It gets sharper after four weeks of quests." : "An estimate from your last eight weeks. It moves as you do."}</p></div>
                    : <p className="small dim" style={{ margin: 0 }}>{p.has_finish ? "Your steps, in your order." : "This one is ongoing. No finish line, just the next step."}</p>}
          </div></section>
          <Win title="The way there" attr={k} aside={p.milestones.length ? `${p.milestones.filter((m) => m.done).length} of ${p.milestones.length} done` : undefined}>
            <div className="winbody stack">
              {p.milestones.length === 0 && <p className="empty" style={{ margin: 0 }}>Add a first step, and Ascend can map the way.</p>}
              <div className="chapters">{p.milestones.map((m, i) => ({ m, i })).reverse().map(({ m, i }) => (
                <div key={m.id} className={`ch ${m.done ? "done" : ""}`}>
                  <button type="button" className="mk" aria-pressed={m.done} aria-label={`${m.done ? "Reopen" : "Mark as reached"}: ${m.title}`}
                    onClick={() => call(() => api(`/milestones/${m.id}`, { method: "PATCH", body: { done: !m.done } }), m.done ? undefined : "Milestone reached.")}>{m.done ? "✓" : i + 1}</button>
                  <div style={{ paddingTop: 4, gridColumn: "2 / -1" }}><b>{m.title}</b><div className="tiny dim">{m.done ? "Done" : m.range ? rangeLabel(m.range) : ""}</div>
                    {i === first && next && p.status === "active" && <div className="banner stack" style={{ marginTop: 10, gap: 8 }}><div><span className="tiny dim">Next step</span><br /><b>{next.title}</b> <span className="dim">· {next.minutes} min</span></div>
                      {next.quest_id ? <span className="small" style={{ color: "var(--good)" }}>In your quests ✓</span>
                        : <button type="button" className="btn sm" style={{ alignSelf: "flex-start" }} onClick={() => flow.schedule({ title: next.title, attribute: k, goal_id: id, milestone_id: next.milestone_id, skill_id: goal.skill_id, kind: "main", estimated_minutes: next.minutes, description: `The next small step towards “${p.title}”.` })}>Add this step</button>}</div>}
                  </div></div>))}</div>
              {p.status === "active" && <form className="row" style={{ flexWrap: "nowrap" }} onSubmit={(e) => { e.preventDefault(); const title = step.trim(); if (title) void call(async () => { await api(`/goals/${id}/milestones`, { method: "POST", body: { title } }); setStep(""); }); }}>
                <input type="text" aria-label="Add a step" placeholder="Add a step" value={step} maxLength={160} onChange={(e) => setStep(e.target.value)} /><button type="submit" className="btn sm" disabled={!step.trim()}>Add</button></form>}
            </div></Win>
          <GoalQuests g={goal} />
        </div>
        <div className="stack">
          {p.on_path && p.status === "active" && p.has_finish && p.milestones.length > 0 && <Win title="Choose your pace" attr={k}><div className="winbody stack">
            <Seg full label="Pace" value={p.pace} onChange={(v: Pace) => put({ pace: v })} options={p.paces.map((x) => ({ value: x.key, label: x.label }))} />
            <p style={{ margin: 0 }} aria-live="polite">About {pace.minutes_a_week} minutes a week.{p.pace === "yours" ? "" : ` ${lane.name} takes a ${p.pace === "more" ? "bigger" : "smaller"} share of your week.`}</p>
            {pace.range && <div className="fc">{p.paces.map((x) => <PaceBar key={x.key} on={x.key === p.pace} label={x.label} r={x.range} pos={pos} />)}
              <div className="ax"><span /><div><b>Now</b><b>{new Date(end).toLocaleDateString("en-GB", { month: "short", year: "numeric" })}</b></div></div></div>}
            {!p.first_guess && <p className="tiny dim" style={{ margin: 0 }}>Weeks off are already counted in every pace.</p>}</div></Win>}
          <Win title="This goal" attr={k}><div className="winbody row">
            <button type="button" className="btn sm" onClick={() => setEditing(true)}>Edit</button>
            {p.status === "active" && <><button type="button" className="btn sm" onClick={() => status("completed", "Main quest complete. +300 XP")}>Mark complete</button><button type="button" className="btn sm" onClick={() => status("dormant", "Parked. Everything stays as it is.")}>Park it</button></>}
            {p.status !== "active" && p.status !== "archived" && <button type="button" className="btn ghost sm" onClick={() => status(p.status === "completed" ? "archived" : "abandoned", "Put away.")}>Put it away</button>}
          </div></Win>
        </div>
      </div>
    </div>
  );
}

function PaceBar({ label, on, r, pos }: { label: string; on: boolean; r: DateRange | null; pos: (iso: string) => number }) {
  if (!r) return null;
  const a = pos(r.from), b = pos(r.to);
  return <div className={on ? "on" : ""}><span>{label}</span><div><i style={{ left: `${a}%`, width: `${Math.max(2, b - a)}%` }} /></div><small>{rangeLabel(r)}</small></div>;
}

function GoalQuests({ g }: { g: Goal }) {
  const quests = useQuests(`goal_id=${g.id}&status=planned,in_progress,paused,done`);
  if (!quests.data?.length) return null;
  const shown = [...quests.data.filter((q) => q.status !== "done"), ...quests.data.filter((q) => q.status === "done").slice(0, 3)];
  return <Win title="Quests on this path" attr={g.attribute}><div className="qlist">{shown.map((q) => <QuestRow key={q.id} q={q} showDate />)}</div></Win>;
}
