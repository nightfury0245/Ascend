import PrivacyNote from "../components/PrivacyNote";
import { useQuery } from "@tanstack/react-query";
import { useEffect, useState, type ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";
import { api, issues } from "../api/client";
import { keys, useAttributes, useBlocks, useCapacity, useRefreshAll, useStatus } from "../api/hooks";
import type { Me } from "../api/types";
import { BlockRow, type BlockDraft } from "../components/BlocksEditor";
import { Glyph, STRENGTH, Seg, Strength, Win, acStyle, fmtDate, useToast } from "../components/ui";
import { QUEST_SOUND_KEY, questSoundEnabled } from "../components/questSound";
import { TakeBreak } from "../components/Returning";
import { Calling } from "../components/Calling";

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
      <div className="topbar"><h1 className="h1">Player</h1><span className="spacer" /><button type="button" className="btn ghost" onClick={onLogout}>Sign out</button></div>
      <div className="grid-player">
        <div className="stack"><NorthStar /><Lanes /></div>
        <div className="stack"><Helps me={me} onChanged={onChanged} /><Privacy me={me} onChanged={onChanged} /><BreakSettings /></div>
      </div>
      <h2 className="h2" style={{ margin: "28px 0 14px" }}>Settings</h2>
      <div className="grid-player">
        <div className="stack"><Profile me={me} onChanged={onChanged} /><Capacity /><Blocks /></div>
        <div className="stack"><FeedbackSound /><Calling /><Devices /><Password /><Data onDeleted={onDeleted} /><TestingTools /></div>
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
    <p className="tiny dim">Saved on this device. It plays once per quest.</p>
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
  const ns = useQuery({ queryKey: keys.northStar, queryFn: () => api<{ statement: string } | null>("/north-star") });
  const refresh = useRefreshAll();
  const toast = useToast();
  const [text, setText] = useState("");
  useEffect(() => { if (ns.data !== undefined) setText(ns.data?.statement ?? ""); }, [ns.data]);
  const save = async () => { try { await api("/north-star", { method: "PUT", body: { statement: text.trim() } }); refresh(); toast(text.trim() ? "North Star updated." : "Cleared. It can take shape again whenever you like."); } catch (e) { toast(issues(e), true); } };
  return (
    <Section id="north-star" title="North Star">
      <div className="field"><label htmlFor="nss">The life you’re building</label><input id="nss" type="text" maxLength={200} value={text} placeholder="Taking shape from what you do" onChange={(e) => setText(e.target.value)} /></div>
      <p className="small dim" style={{ margin: 0 }}>Never scored. Change it or clear it whenever you like.</p>
      <div><button type="button" className="btn" disabled={text.trim() === (ns.data?.statement ?? "")} onClick={save}>Save</button></div>
    </Section>
  );
}

const EASY = [10, 20, 30, 45, 60];

function Lanes() {
  const lanes = useAttributes();
  const cap = useCapacity();
  const refresh = useRefreshAll();
  const toast = useToast();
  const minutes = Number(cap.data?.weekday_minutes ?? 0);
  const set = async (m: number) => { try { await api("/capacity", { method: "PUT", body: { ...cap.data, weekday_minutes: m, weekend_minutes: m } }); refresh(); } catch (e) { toast(issues(e), true); } };
  return (
    <Section id="lanes" title="Strength of each lane">
      <div className="field"><span className="label">Minutes that feel easy most days</span>
        <Seg full label="Minutes a day" value={minutes} onChange={set} options={(EASY.includes(minutes) || !minutes ? EASY : [...EASY, minutes].sort((a, b) => a - b)).map((v) => ({ value: v, label: String(v) }))} /></div>
      <div className="stack" style={{ gap: 9 }}>{(lanes.data ?? []).map((a) => { const n = STRENGTH[a.priority].level; return (
        <Link key={a.key} to={`/lanes/${a.key}`} className={`wish ${n > 1 ? "up" : ""}`} style={{ ...acStyle(a.key), ["--f" as string]: Math.max(0, n - 1), textDecoration: "none" }}>
          <span className="dia sm"><Glyph k={a.key} size={14} /></span><span><b>{a.name}</b><small>{a.weekly_target_minutes ? `about ${a.weekly_target_minutes} min a week` : "nothing planned"}</small></span><Strength k={a.key} p={a.priority} /></Link>); })}</div>
    </Section>
  );
}

function Toggle({ on, title, detail, onChange }: { on: boolean; title: string; detail: string; onChange: (v: boolean) => Promise<void> }) {
  const [busy, setBusy] = useState(false);
  return <button type="button" className="tog" role="switch" aria-checked={on} disabled={busy} onClick={async () => { setBusy(true); await onChange(!on); setBusy(false); }}><span>{title}<small>{detail}</small></span><i /></button>;
}

function useSwitch(onChanged: () => Promise<void>) {
  const toast = useToast();
  const refresh = useRefreshAll();
  return (key: string, extra: object = {}) => async (v: boolean) => { try { await api("/me", { method: "PATCH", body: { [key]: v, ...extra } }); await onChanged(); refresh(); } catch (e) { toast(issues(e), true); } };
}

function Helps({ me, onChanged }: { me: Me; onChanged: () => Promise<void> }) {
  const set = useSwitch(onChanged);
  return <section id="helps"><Win title="How Ascend helps"><div className="winbody tight">
    <Toggle on={me.shape_quests} title="Easy-start quests" detail="Sizes quests in a Strong lane so they’re easy to begin." onChange={set("shape_quests")} />
    <Toggle on={me.quiet_lines} title="Quiet lines and kept moments" detail="One true line after a quest, at most once a day." onChange={set("quiet_lines")} /></div></Win></section>;
}

function Privacy({ me, onChanged }: { me: Me; onChanged: () => Promise<void> }) {
  const set = useSwitch(onChanged);
  return <section id="planning" style={{ scrollMarginTop: 20 }}><Win title="Privacy"><div className="winbody tight">
    <Toggle on={me.planner_uses_profile} title="Let AI help with my routes" detail="Uses your work answers and the skill names from a CV, never its text. Off: Ascend’s own rules do it." onChange={set("planner_uses_profile", { planning_notice_seen: true })} />
    <Toggle on={me.mind_ai} title="Let AI use my Mind notes" detail="Off unless you turn it on. Mind is wellbeing practice, never a diagnosis." onChange={set("mind_ai")} />
    <p className="small dim" style={{ margin: "10px 0 0" }}>Money quests log what you did, never balances or account numbers. Your export includes the lane each record came from.</p></div></Win></section>;
}

/** Only there when the server runs with UAT_TOOLS, which production refuses. */
function TestingTools() {
  const uat = useQuery({ queryKey: ["health"], queryFn: () => api<{ uat?: boolean }>("/health", { auth: false }), staleTime: Infinity }).data?.uat;
  const refresh = useRefreshAll();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  if (!uat) return null;
  const skip = async (days: 1 | 7) => { setBusy(true); try { await api(`/uat/skip-ahead?days=${days}`, { method: "POST" }); refresh(); toast(days === 1 ? "It’s the next day now." : "It’s a week later now."); } catch (e) { toast(issues(e), true); } finally { setBusy(false); } };
  return <section id="testing" className="uat"><Win title="Testing tools"><div className="winbody stack"><p className="small" style={{ margin: 0 }}>Only in this test copy. Skip ahead to see tomorrow’s quests, or next week’s lane check, right away.</p>
    <div className="row"><button type="button" className="btn" disabled={busy} onClick={() => skip(1)}>Skip a day</button><button type="button" className="btn" disabled={busy} onClick={() => skip(7)}>Skip a week</button></div></div></Win></section>;
}

function Capacity() {
  const cap = useCapacity();
  const refresh = useRefreshAll();
  const toast = useToast();
  const [f, setF] = useState<Record<string, string | number> | null>(null);
  useEffect(() => { if (cap.data) setF(cap.data); }, [cap.data]);
  if (!f) return <Section id="capacity" title="Your days"><div className="loading">{cap.error ? issues(cap.error) : "Loading…"}</div></Section>;
  const save = async () => {
    try { await api("/capacity", { method: "PUT", body: { ...f, weekday_minutes: Number(f.weekday_minutes), weekend_minutes: Number(f.weekend_minutes) } }); refresh(); toast("Saved. Your next plan uses it."); }
    catch (e) { toast(issues(e), true); }
  };
  return (
    <Section id="capacity" title="Your days">
      <div className="grid2">
        <div className="field"><label htmlFor="cwd">Quest minutes on weekdays</label><input id="cwd" type="number" min={0} max={600} value={f.weekday_minutes} onChange={(e) => setF({ ...f, weekday_minutes: e.target.value })} /></div>
        <div className="field"><label htmlFor="cwe">Quest minutes at weekends</label><input id="cwe" type="number" min={0} max={900} value={f.weekend_minutes} onChange={(e) => setF({ ...f, weekend_minutes: e.target.value })} /></div>
        <div className="field"><label htmlFor="cwk">Wake</label><input id="cwk" type="time" value={String(f.wake_time)} onChange={(e) => setF({ ...f, wake_time: e.target.value })} /></div>
        <div className="field"><label htmlFor="csl">Sleep</label><input id="csl" type="time" value={String(f.sleep_time)} onChange={(e) => setF({ ...f, sleep_time: e.target.value })} /></div>
      </div>
      <div className="field"><span className="label">Best time for quests</span>
        <Seg label="Best time for quests" value={String(f.preferred_window)} onChange={(v) => setF({ ...f, preferred_window: v })} options={[{ value: "morning", label: "Morning" }, { value: "evening", label: "Evening" }, { value: "any", label: "Any" }]} /></div>
      <div><button type="button" className="btn" onClick={save}>Save</button></div>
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
      <p className="tiny dim" style={{ margin: 0 }}>The planner never schedules over these. Exercise time can hold Body quests, relationship time Relationships quests, and leisure time Mind and Learning quests.</p>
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
      const a = document.createElement("a"); a.href = url; a.download = `ascend-export-${new Date().toISOString().slice(0, 10)}.json`; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) { toast(issues(e), true); }
  };
  const del = async () => {
    try { await api("/me", { method: "DELETE", body: { password: pw } }); await onDeleted(); } catch (e) { toast(issues(e), true); }
  };
  return (
    <Section id="data" title="Your data">
      <PrivacyNote />
      <hr className="sep" style={{ margin: "4px 0" }} />
      <p className="small dim" style={{ margin: 0 }}>Everything Ascend knows about you, as a file you can keep.</p>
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
