import { useQuery } from "@tanstack/react-query";
import { useEffect, useState, type ReactNode } from "react";
import { useLocation } from "react-router-dom";
import { api, issues } from "../api/client";
import { keys, useAttributes, useBlocks, useCapacity, useRefreshAll, useStatus } from "../api/hooks";
import type { Me, Priority } from "../api/types";
import { BlockRow, type BlockDraft } from "../components/BlocksEditor";
import { ATTR, Glyph, Seg, Win, acStyle, fmtDate, useToast } from "../components/ui";
import { QUEST_SOUND_KEY, questSoundEnabled } from "../components/questSound";
import { TakeBreak } from "../components/Returning";
import { Calling } from "../components/Calling";

const PRIOS: { value: Priority; label: string }[] = [{ value: "focus", label: "Focus" }, { value: "grow", label: "Grow" }, { value: "maintain", label: "Maintain" }, { value: "dormant", label: "Dormant" }];

function Section({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return <section id={id} style={{ scrollMarginTop: 20 }}><Win title={title}><div className="winbody stack">{children}</div></Win></section>;
}

export default function PlayerPage({ me, onLogout, onChanged, onDeleted }: { me: Me; onLogout: () => Promise<void>; onChanged: () => Promise<void>; onDeleted: () => Promise<void> }) {
  const loc = useLocation();
  useEffect(() => {
    if (loc.hash) setTimeout(() => document.getElementById(loc.hash.slice(1))?.scrollIntoView({ behavior: "smooth" }), 150);
  }, [loc.hash]);
  return (
    <>
      <div className="topbar"><h1 className="h1">Player</h1><span className="spacer" /><a className="btn" href="#calling">Call Ascend</a><button type="button" className="btn ghost" onClick={onLogout}>Sign out</button></div>
      <div className="grid-player">
        <div className="stack">
          <Profile me={me} onChanged={onChanged} />
          <NorthStar />
          <Priorities />
          <Capacity />
          <BreakSettings />
        </div>
        <div className="stack">
          <Blocks />
          <Devices />
          <Planning me={me} onChanged={onChanged} />
          <FeedbackSound />
          <Calling />
          <Password />
          <Data onDeleted={onDeleted} />
        </div>
      </div>
    </>
  );
}

function BreakSettings() {
  const s = useStatus();
  return <Section id="break" title="Take a break">{s.data ? <TakeBreak current={s.data.break} /> : <p className="dim">{s.error ? issues(s.error) : "Loading…"}</p>}</Section>;
}

function FeedbackSound() {
  const [enabled, setEnabled] = useState(questSoundEnabled);
  return <Section id="feedback-sound" title="Completion feedback">
    <label><input type="checkbox" checked={enabled} onChange={(e) => {
      const next = e.target.checked;
      try { localStorage.setItem(QUEST_SOUND_KEY, next ? "on" : "off"); setEnabled(next); } catch { /* storage blocked */ }
    }} /> Play a short sound when a quest is cleared</label>
    <p className="tiny dim">Saved on this device. No sound for setup or an uncleared attempt.</p>
  </Section>;
}

function Profile({ me, onChanged }: { me: Me; onChanged: () => Promise<void> }) {
  const toast = useToast();
  const [f, setF] = useState({ display_name: me.display_name, timezone: me.timezone, title: me.title });
  const zones = (Intl as unknown as { supportedValuesOf?: (k: string) => string[] }).supportedValuesOf?.("timeZone") ?? [me.timezone];
  const save = async () => {
    try { await api("/me", { method: "PATCH", body: f }); await onChanged(); toast("Profile saved."); } catch (e) { toast(issues(e), true); }
  };
  return (
    <Section id="profile" title="Profile">
      <div className="tiny dim">{me.email}</div>
      <div className="grid2">
        <div className="field"><label htmlFor="pn">Name</label><input id="pn" type="text" maxLength={80} value={f.display_name} onChange={(e) => setF({ ...f, display_name: e.target.value })} /></div>
        <div className="field"><label htmlFor="ptl">Title</label><input id="ptl" type="text" maxLength={80} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} /></div>
      </div>
      <div className="field"><label htmlFor="ptz">Time zone</label>
        <select id="ptz" value={f.timezone} onChange={(e) => setF({ ...f, timezone: e.target.value })}>{(zones.includes(f.timezone) ? zones : [f.timezone, ...zones]).map((z) => <option key={z} value={z}>{z}</option>)}</select>
        <span className="hint">Your day rolls over at local midnight in this zone.</span></div>
      <div><button type="button" className="btn" disabled={!f.display_name.trim()} onClick={save}>Save profile</button></div>
    </Section>
  );
}

function NorthStar() {
  const ns = useQuery({ queryKey: keys.northStar, queryFn: () => api<{ statement: string; values: string[]; aspiration: string | null } | null>("/north-star") });
  const refresh = useRefreshAll();
  const toast = useToast();
  const [f, setF] = useState<{ statement: string; values: string; aspiration: string } | null>(null);
  useEffect(() => { if (ns.data !== undefined) setF({ statement: ns.data?.statement ?? "", values: (ns.data?.values ?? []).join(", "), aspiration: ns.data?.aspiration ?? "" }); }, [ns.data]);
  if (!f) return <Section id="north-star" title="North Star"><div className="loading">Loading…</div></Section>;
  const values = f.values.split(",").map((s) => s.trim()).filter(Boolean);
  const save = async () => {
    try { await api("/north-star", { method: "PUT", body: { statement: f.statement.trim(), values, aspiration: f.aspiration.trim() || null } }); refresh(); toast("North Star updated."); }
    catch (e) { toast(issues(e), true); }
  };
  return (
    <Section id="north-star" title="North Star">
      <div className="field"><label htmlFor="nss">The life you're building</label><textarea id="nss" maxLength={500} value={f.statement} onChange={(e) => setF({ ...f, statement: e.target.value })} /></div>
      <div className="field"><label htmlFor="nsv">Values (one to three, comma-separated)</label><input id="nsv" type="text" value={f.values} onChange={(e) => setF({ ...f, values: e.target.value })} />
        {values.length > 3 && <span className="err">Three values at most.</span>}</div>
      <div className="field"><label htmlFor="nsa">In five years… (optional)</label><input id="nsa" type="text" maxLength={1000} value={f.aspiration} onChange={(e) => setF({ ...f, aspiration: e.target.value })} /></div>
      <div><button type="button" className="btn" disabled={f.statement.trim().length < 3 || values.length < 1 || values.length > 3} onClick={save}>Save North Star</button></div>
    </Section>
  );
}

function Priorities() {
  const attrs = useAttributes();
  const refresh = useRefreshAll();
  const toast = useToast();
  const set = async (k: string, p: Priority) => {
    try { await api(`/attributes/${k}`, { method: "PATCH", body: { priority: p } }); refresh(); } catch (e) { toast(issues(e), true); }
  };
  return (
    <Section id="priorities" title="Priorities">
      <p className="tiny dim" style={{ margin: 0 }}>Up to two Focus attributes. Dormant attributes get no quests and no nudges, and keep everything they've earned.</p>
      <div>{(attrs.data ?? []).map((a) => (
        <div className="prow" key={a.key} style={acStyle(a.key)}>
          <span className="row" style={{ flexWrap: "nowrap" }}><Glyph k={a.key} /><b className="small">{ATTR[a.key].name}</b></span>
          <Seg label={`${a.name} priority`} value={a.priority} options={PRIOS} onChange={(p) => set(a.key, p)} />
        </div>))}</div>
    </Section>
  );
}

function Capacity() {
  const cap = useCapacity();
  const refresh = useRefreshAll();
  const toast = useToast();
  const [f, setF] = useState<Record<string, string | number> | null>(null);
  useEffect(() => { if (cap.data) setF(cap.data); }, [cap.data]);
  if (!f) return <Section id="capacity" title="Time and capacity"><div className="loading">{cap.error ? issues(cap.error) : "Loading…"}</div></Section>;
  const save = async () => {
    try { await api("/capacity", { method: "PUT", body: { ...f, weekday_minutes: Number(f.weekday_minutes), weekend_minutes: Number(f.weekend_minutes) } }); refresh(); toast("Capacity saved. Tomorrow's plan will use it; regenerate today's plan to apply it now."); }
    catch (e) { toast(issues(e), true); }
  };
  return (
    <Section id="capacity" title="Time and capacity">
      <div className="grid2">
        <div className="field"><label htmlFor="cwd">Focus minutes on weekdays</label><input id="cwd" type="number" min={0} max={600} value={f.weekday_minutes} onChange={(e) => setF({ ...f, weekday_minutes: e.target.value })} /></div>
        <div className="field"><label htmlFor="cwe">Focus minutes at weekends</label><input id="cwe" type="number" min={0} max={900} value={f.weekend_minutes} onChange={(e) => setF({ ...f, weekend_minutes: e.target.value })} /></div>
        <div className="field"><label htmlFor="cwk">Wake</label><input id="cwk" type="time" value={String(f.wake_time)} onChange={(e) => setF({ ...f, wake_time: e.target.value })} /></div>
        <div className="field"><label htmlFor="csl">Sleep</label><input id="csl" type="time" value={String(f.sleep_time)} onChange={(e) => setF({ ...f, sleep_time: e.target.value })} /></div>
      </div>
      <div className="field"><span className="label">Best focus window</span>
        <Seg label="Best focus window" value={String(f.preferred_window)} onChange={(v) => setF({ ...f, preferred_window: v })} options={[{ value: "morning", label: "Morning" }, { value: "evening", label: "Evening" }, { value: "any", label: "Any" }]} /></div>
      <div><button type="button" className="btn" onClick={save}>Save capacity</button></div>
    </Section>
  );
}

function Blocks() {
  const blocks = useBlocks();
  const refresh = useRefreshAll();
  const toast = useToast();
  const [drafts, setDrafts] = useState<BlockDraft[]>([]);
  const [dirty, setDirty] = useState<Set<number>>(new Set());
  useEffect(() => { if (blocks.data) { setDrafts(blocks.data.filter((b) => b.active).map(({ id, label, category, start_time, end_time, days_of_week }) => ({ id, label, category, start_time, end_time, days_of_week }))); setDirty(new Set()); } }, [blocks.data]);
  const save = async (i: number) => {
    const { id, ...b } = drafts[i];
    try {
      if (id) await api(`/protected-blocks/${id}`, { method: "PATCH", body: b }); else await api("/protected-blocks", { method: "POST", body: b });
      toast("Protected time saved."); refresh();
    } catch (e) { toast(issues(e), true); }
  };
  const remove = async (i: number) => {
    const d = drafts[i];
    if (!d.id) { setDrafts(drafts.filter((_, j) => j !== i)); return; }
    try { await api(`/protected-blocks/${d.id}`, { method: "DELETE" }); toast("Removed."); refresh(); } catch (e) { toast(issues(e), true); }
  };
  return (
    <Section id="blocks" title="Protected time">
      <p className="tiny dim" style={{ margin: 0 }}>The planner never schedules over these. Exercise time can host Workout and Health quests; relationship time can host Relationships quests.</p>
      {blocks.isLoading && <div className="loading">Loading…</div>}
      {drafts.map((b, i) => (
        <div key={b.id ?? `new${i}`}>
          <BlockRow b={b} onChange={(nb) => { setDrafts(drafts.map((x, j) => (j === i ? nb : x))); setDirty(new Set(dirty).add(i)); }} onRemove={() => remove(i)} />
          {(dirty.has(i) || !b.id) && <button type="button" className="btn sm" disabled={!b.label.trim() || !b.days_of_week.length || b.start_time === b.end_time} onClick={() => save(i)}>Save</button>}
        </div>))}
      <div><button type="button" className="btn sm" onClick={() => setDrafts([...drafts, { label: "New block", category: "other", start_time: "18:00", end_time: "19:00", days_of_week: [0, 1, 2, 3, 4] }])}>Add protected time</button></div>
    </Section>
  );
}

function Devices() {
  const devs = useQuery({ queryKey: keys.devices, queryFn: () => api<{ id: string; kind: string; name: string; scope: string; last_seen_at: string | null; current: boolean }[]>("/devices") });
  const toast = useToast();
  const revoke = async (id: string) => { try { await api(`/devices/${id}`, { method: "DELETE" }); toast("Device signed out."); void devs.refetch(); } catch (e) { toast(issues(e), true); } };
  return (
    <Section id="devices" title="Devices">
      {(devs.data ?? []).map((d) => (
        <div key={d.id} className="prow">
          <div><b className="small">{d.name}</b> <span className="tag">{d.kind === "wall" ? "Wall display" : d.kind === "ios" ? "iPhone" : "Web"}</span>{d.current && <span className="tag good" style={{ marginLeft: 6 }}>This device</span>}
            <div className="tiny dim">{d.scope === "display" ? "Display only: sees no private data" : "Full access"}{d.last_seen_at ? ` · last seen ${fmtDate(d.last_seen_at)}` : ""}</div></div>
          {!d.current && <button type="button" className="btn ghost sm" onClick={() => revoke(d.id)} aria-label={`Revoke ${d.name}`}>Revoke</button>}
        </div>))}
      <p className="tiny faint" style={{ margin: 0 }}>The iPhone app and wall display will appear here when they're connected.</p>
    </Section>
  );
}

/** Settings for planning data (ACTIVATION_CORRECTION_2026-11-10, "Consent and data-use behavior"). */
function Planning({ me, onChanged }: { me: Me; onChanged: () => Promise<void> }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const set = async (on: boolean) => {
    setBusy(true);
    try { await api("/me", { method: "PATCH", body: { planner_uses_profile: on, planning_notice_seen: true } }); await onChanged(); toast(on ? "The AI Director can use your answers." : "Routes will be drafted from your answers without AI."); }
    catch (e) { toast(issues(e), true); } finally { setBusy(false); }
  };
  return (
    <Section id="planning" title="Planning data">
      <label className="check small"><input type="checkbox" checked={me.planner_uses_profile} disabled={busy} onChange={(e) => set(e.target.checked)} />
        <span>Let the AI Director use my profile answers (like my Career outcome, note and the skills from my CV) to draft and revise routes.</span></label>
      <p className="tiny dim" style={{ margin: 0 }}>Off: routes are drafted by the app's own rules instead. Health details and CV text are never sent to it.
        A CV can be removed from the Career Scan at any time.</p>
    </Section>
  );
}

function Password() {
  const toast = useToast();
  const [cur, setCur] = useState(""); const [next, setNext] = useState("");
  const save = async () => {
    try { await api("/me/password", { method: "POST", body: { current_password: cur, new_password: next } }); setCur(""); setNext(""); toast("Password changed. Other devices have been signed out."); }
    catch (e) { toast(issues(e), true); }
  };
  return (
    <Section id="security" title="Password">
      <div className="grid2">
        <div className="field"><label htmlFor="pwc">Current password</label><input id="pwc" type="password" autoComplete="current-password" value={cur} onChange={(e) => setCur(e.target.value)} /></div>
        <div className="field"><label htmlFor="pwn">New password</label><input id="pwn" type="password" autoComplete="new-password" value={next} onChange={(e) => setNext(e.target.value)} /><span className="hint">At least 8 characters.</span></div>
      </div>
      <div><button type="button" className="btn" disabled={!cur || next.length < 8} onClick={save}>Change password</button></div>
    </Section>
  );
}

function Data({ onDeleted }: { onDeleted: () => Promise<void> }) {
  const toast = useToast();
  const [confirm, setConfirm] = useState(false);
  const [pw, setPw] = useState("");
  const exportData = async () => {
    try {
      const data = await api("/me/export");
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
      const a = document.createElement("a"); a.href = url; a.download = `player-system-export-${new Date().toISOString().slice(0, 10)}.json`; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) { toast(issues(e), true); }
  };
  const del = async () => {
    try { await api("/me", { method: "DELETE", body: { password: pw } }); await onDeleted(); } catch (e) { toast(issues(e), true); }
  };
  return (
    <Section id="data" title="Your data">
      <p className="small dim" style={{ margin: 0 }}>Everything the System knows about you, as JSON. Your data stays on your server.</p>
      <div><button type="button" className="btn" onClick={exportData}>Download export</button></div>
      <hr className="sep" style={{ margin: "4px 0" }} />
      {!confirm ? <div><button type="button" className="btn danger sm" onClick={() => setConfirm(true)}>Delete account…</button></div> : (
        <div className="banner warn stack" style={{ gap: 10 }}>
          <b>This permanently deletes your Player, every quest, all evidence and history. It can't be undone.</b>
          <div className="field"><label htmlFor="dpw">Confirm with your password</label><input id="dpw" type="password" autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} /></div>
          <div className="row"><button type="button" className="btn danger" disabled={!pw} onClick={del}>Delete everything</button><button type="button" className="btn ghost" onClick={() => setConfirm(false)}>Keep my account</button></div>
        </div>)}
    </Section>
  );
}
