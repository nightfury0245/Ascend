import { useState } from "react";
import { api, issues, newKey } from "../api/client";

interface Plan {
  revision: string; cue_key: string; cue_text: string; first_step: string;
  rehearsed_at: string | null; stale: boolean;
}
interface StartPlan {
  plan: Plan | null; eligible: boolean;
  suggestion: { first_step: string; quest_hash: string; cues: { key: string; text: string }[] };
}

export function QuestStartPlan({ questId }: { questId: string }) {
  const [data, setData] = useState<StartPlan | null>(null);
  const [cue, setCue] = useState("open_quest");
  const [custom, setCustom] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(true);
  const path = `/quests/${questId}/action-plan`;
  const load = async () => {
    setBusy(true); setError("");
    try {
      const value = await api<StartPlan>(path);
      setData(value); setCue(value.plan?.cue_key ?? "open_quest");
      setEditing(!value.plan || value.plan.stale);
      setCustom(value.plan?.cue_key === "custom" ? value.plan.cue_text : "");
    } catch (e) { setError(issues(e)); } finally { setBusy(false); }
  };
  const save = async (rehearsed = false) => {
    if (!data) return;
    setBusy(true); setError("");
    try { setData(await api<StartPlan>(path, { method: "PUT", idempotencyKey: newKey(), body: {
      revision: data.plan?.revision ?? null, quest_hash: data.suggestion.quest_hash,
      cue_key: cue, cue_text: cue === "custom" ? custom : "", rehearsed,
    } })); setEditing(false); } catch (e) { setError(issues(e)); } finally { setBusy(false); }
  };
  const remove = async () => {
    if (!data?.plan) return;
    setBusy(true); setError("");
    try { setData(await api<StartPlan>(`${path}?revision=${data.plan.revision}`, { method: "DELETE" })); setEditing(true); }
    catch (e) { setError(issues(e)); } finally { setBusy(false); }
  };
  const text = cue === "custom" ? custom.trim() : data?.suggestion.cues.find((c) => c.key === cue)?.text;
  const saved = data?.plan;
  const unchanged = saved && !saved.stale && saved.cue_key === cue && saved.cue_text === text;
  return <details className="start-plan" onToggle={(e) => { if (e.currentTarget.open && !data && !busy) void load(); }}>
    <summary>Plan my next start · optional</summary>
    <div className="stack" style={{ paddingTop: 12 }}>
      <p className="small dim" style={{ margin: 0 }}>Pick a moment that fits your life. You can start the quest now without saving a plan.</p>
      {busy && !data && <p role="status">Loading your plan…</p>}
      {data?.eligible && <>
        {saved && <div className="banner"><b>{saved.stale ? "Quest changed — review this plan" : "Saved start plan"}</b>
          <p className="small">If {saved.cue_text}, then I'll start here: {saved.first_step}</p></div>}
        {editing && <><div className="row" role="group" aria-label="Choose a start cue">
          {data.suggestion.cues.map((c) => <button key={c.key} type="button" className="btn sm" aria-pressed={cue === c.key}
            disabled={busy} onClick={() => setCue(c.key)}>{c.text}</button>)}
          <button type="button" className="btn sm" aria-pressed={cue === "custom"} disabled={busy} onClick={() => setCue("custom")}>My own cue</button>
        </div>
        {cue === "custom" && <label className="field">My start cue
          <input type="text" maxLength={120} value={custom} disabled={busy} placeholder="I finish my morning meeting"
            onChange={(e) => setCustom(e.target.value)} /></label>}
        {!unchanged && <p className="small" aria-label="Start plan preview">If {text || "my chosen moment happens"}, then I'll start here: {data.suggestion.first_step}</p>}
        </>}
        <div className="row">
          {editing && <button type="button" className="btn" disabled={busy || !text || !!unchanged} onClick={() => save()}>Save start plan</button>}
          {!editing && saved && <button type="button" className="btn sm" disabled={busy} onClick={() => setEditing(true)}>Edit plan</button>}
          {saved && <button type="button" className="btn ghost sm" disabled={busy} onClick={remove}>Remove plan</button>}
          {unchanged && !saved.rehearsed_at && <button type="button" className="btn ghost sm" disabled={busy} onClick={() => save(true)}>I've pictured this start</button>}
        </div>
        {saved?.rehearsed_at && unchanged && <p className="tiny dim" role="status">You marked this start as pictured.</p>}
      </>}
      {data && !data.eligible && <p className="small">Start plans are available for active Work & Contribution quests.</p>}
      {error && <div role="alert"><p className="err">{error}</p><button type="button" className="btn sm" disabled={busy} onClick={load}>Reload saved plan</button></div>}
      <p className="tiny dim">No reminder is set. Saving or picturing a plan earns no XP; record only work you actually do.</p>
    </div>
  </details>;
}
