import { useEffect, useState } from "react";
import { Link, Navigate, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, issues } from "../api/client";
import { useAttribute, useAttributes, useRefreshAll, useSkill, useStatus } from "../api/hooks";
import type { AttrKey, AttributeDetail, LaneMove, LogEntry, Priority, Skill } from "../api/types";
import { ATTR_ORDER } from "../api/types";
import { QuestRow } from "../components/QuestRow";
import { useQuestFlow } from "../flows/QuestFlow";
import { ATTR, Bar, Glyph, LineChart, Pips, Radar, STRENGTH, STRENGTHS, Seg, Win, acStyle, cap, fmtDate, useToast } from "../components/ui";

export default function LanesPage() {
  const { key } = useParams();
  if (key && (ATTR_ORDER as string[]).includes(key)) return <Detail key={key} k={key as AttrKey} />;
  return key ? <Navigate to="/lanes" replace /> : <Overview />;
}

function Overview() {
  const attrs = useAttributes();
  const nav = useNavigate();
  if (attrs.isLoading) return <div className="loading">[System] Reading your lanes…</div>;
  if (!attrs.data) return <div className="banner warn" role="alert">{issues(attrs.error)}</div>;
  return (
    <>
      <div className="topbar"><h1 className="h1">Your lanes</h1></div>
      <div className="grid-ov">
        <Win title="Your shape"><div className="winbody stack"><Radar data={attrs.data.map((a) => ({ attribute: a.key, level: a.level, reach: a.reach, priority: a.priority }))} big onSelect={(k) => nav(`/lanes/${k}`)} />
          <p className="tiny dim" style={{ margin: 0, textAlign: "center" }}>Each lane grows on its own scale. Time away never shrinks your shape.</p></div></Win>
        <div className="acards">{attrs.data.map((a) => (
          <Link key={a.key} to={`/lanes/${a.key}`} className="win acard" style={acStyle(a.key)}><div className="winbody stack" style={{ gap: 9 }}>
            <div className="row" style={{ justifyContent: "space-between", flexWrap: "nowrap" }}><div className="row" style={{ flexWrap: "nowrap" }}><Glyph k={a.key} size={22} /><span className="aname">{a.name}</span></div><span className="lvn"><small>Level</small> {a.level}</span></div>
            <div className="tiny dim">{a.subtitle}</div><Bar fraction={a.xp.into_level / Math.max(1, a.xp.for_next)} attr={a.key} /></div></Link>))}</div>
      </div>
    </>
  );
}

function Detail({ k }: { k: AttrKey }) {
  const d = useAttribute(k);
  const [tab, setTab] = useState<"skills" | "quests" | "history">("skills");
  const [params] = useSearchParams();
  useEffect(() => { if (params.get("skill")) setTab("skills"); }, [params]);
  return (
    <div style={acStyle(k)}>
      <nav className="tabs" aria-label="Lanes" style={{ marginTop: 0 }}><Link to="/lanes">All</Link>
        {ATTR_ORDER.map((a) => <Link key={a} to={`/lanes/${a}`} style={acStyle(a)} aria-current={a === k ? "page" : undefined} aria-label={ATTR[a].name}><Glyph k={a} size={16} /><span className="desk">{ATTR[a].name}</span></Link>)}</nav>
      {d.isLoading && <div className="loading">[System] Reading {ATTR[k].name}…</div>}
      {d.error && <div className="banner warn" role="alert">{issues(d.error)}</div>}
      {d.data && <>
        <Header d={d.data} />
        {d.data.moves.slice(0, 1).map((m) => <Moved key={m.move_id} m={m} />)}
        <ScanBanner k={k} />
        <div className="tabs" role="group" aria-label="Lane views">{([["skills", "Skills"], ["quests", "Quests"], ["history", "History"]] as const).map(([v, l]) =>
          <button key={v} type="button" aria-current={tab === v ? "true" : undefined} onClick={() => setTab(v)}>{l}</button>)}</div>
        {tab === "skills" && <Skills d={d.data} />}
        {tab === "quests" && <QuestsAndGoals d={d.data} />}
        {tab === "history" && <div className="stack">
          <Win title="Development over time" attr={k}><div className="winbody"><LineChart label={`${ATTR[k].name} development, last 12 weeks`} series={[{ name: "Development", color: ATTR[k].color, points: d.data.history.map((h) => ({ x: h.date, y: h.development })) }]} />
            <p className="tiny dim" style={{ marginBottom: 0 }}>Moves when a skill is verified, so flat stretches are normal.</p></div></Win>
          <Win title="System log" attr={k}><div className="winbody tight"><LogList items={d.data.log} /></div></Win></div>}
      </>}
    </div>
  );
}

function Header({ d }: { d: AttributeDetail }) {
  const refresh = useRefreshAll();
  const toast = useToast();
  const set = async (p: Priority) => { try { await api(`/attributes/${d.key}`, { method: "PATCH", body: { priority: p } }); refresh(); } catch (e) { toast(issues(e), true); } };
  return (
    <section className="win ahead" style={acStyle(d.key)}>
      <div className="winbody row" style={{ gap: 20 }}>
        <div className="abig"><Glyph k={d.key} size={28} /></div>
        <div className="who" style={{ flex: "1 1 190px", minWidth: 0 }}><h1 className="h1">{d.name}</h1><div className="dim small">{d.subtitle}</div></div>
        <div className="astat"><div className="k">Level</div><div className="v">{d.level}</div></div>
        <div className="field" style={{ flex: "1 1 300px" }}><span className="label">How strongly do you want to focus here?</span>
          <Seg full label="Strength" value={d.priority} options={STRENGTHS.map((value) => ({ value, label: STRENGTH[value].name }))} onChange={set} /><span className="small" aria-live="polite">{STRENGTH[d.priority].text}</span></div>
      </div>
      <details className="personal more"><summary>More numbers</summary><div>
        <div className="xpline"><span>Time this lane gets</span><b>{d.weekly_target_minutes ? `about ${d.weekly_target_minutes} min a week` : "none for now"}</b></div>
        <div className="xpline"><span>Development, from verified skills</span><b>{d.development} of 100</b></div>
        <div className="xpline"><span>XP</span><b>{d.xp.total}</b></div>
        {d.touches > 0 && <div className="xpline"><span>Touched by quests in other lanes</span><b>{d.touches}</b></div>}</div></details>
    </section>
  );
}

function Moved({ m }: { m: LaneMove }) {
  const refresh = useRefreshAll();
  const toast = useToast();
  const undo = async () => { try { await api(`/lanes/moves/${m.move_id}`, { method: "DELETE" }); toast(`${m.skill_name} is back in ${ATTR[m.from].name}.`); } catch (e) { toast(issues(e), true); } finally { refresh(); } };
  return <div className="banner row" style={{ marginTop: 14 }}><span>{m.skill_name} moved to {ATTR[m.to].name}.</span><span className="spacer" /><button type="button" className="btn sm" onClick={undo}>Undo</button></div>;
}

/** Body and Work each have a short scan that leads to a first route. It stays on its lane's page until used or set aside. */
function ScanBanner({ k }: { k: AttrKey }) {
  const scan = useStatus().data?.scans.find((s) => s.lane === k && (s.status === "new" || s.status === "draft"));
  if (!scan) return null;
  return <Link to={`/scan/${k}`} className="banner row" style={{ ...acStyle(k), marginTop: 14, color: "inherit", textDecoration: "none" }}><span><b>{scan.title}</b><br /><span className="small dim">{scan.promise}</span></span><span className="spacer" /><span className="btn sm">{scan.status === "draft" ? "Continue" : "Open"}</span></Link>;
}

/* ---------------------------------------------------------------- skills */

function Skills({ d }: { d: AttributeDetail }) {
  const [params, setParams] = useSearchParams();
  const flat = d.skills.flatMap((s) => [s, ...(s.children ?? [])]);
  const selected = params.get("skill") && flat.some((s) => s.id === params.get("skill")) ? params.get("skill") : null;
  const select = (id: string) => setParams({ skill: id }, { replace: true });
  const tops = d.skills;
  const n = Math.max(1, tops.length);
  return (
    <div className="grid-side">
      <Win title="Skill tree" attr={d.key} aside={`${tops.filter((s) => !s.undiscovered).length} of ${tops.length} awake`}>
        <div className="winbody treewrap">
          <div className="constel" role="group" aria-label={`${d.name} skills`}>
            <svg className="links" aria-hidden="true">
              {tops.map((s, i) => { const a = -Math.PI / 2 + (i * 2 * Math.PI) / n;
                return <line key={s.id} x1="50%" y1="50%" x2={`${50 + 38 * Math.cos(a)}%`} y2={`${50 + 40 * Math.sin(a)}%`} className={s.state > 0 ? "lit" : ""} />; })}
            </svg>
            <div className="ccore"><div><Glyph k={d.key} size={20} /><span className="num">{d.level}</span></div></div>
            {tops.map((s, i) => { const a = -Math.PI / 2 + (i * 2 * Math.PI) / n;
              return (
                <button key={s.id} type="button" className={`node ${s.undiscovered ? "undis" : "lit"} ${s.private ? "priv" : ""} ${s.near ? "near" : ""} ${selected === s.id ? "sel" : ""}`}
                  style={{ left: `${50 + 38 * Math.cos(a)}%`, top: `${50 + 40 * Math.sin(a)}%` }} onClick={() => select(s.id)}
                  aria-label={`${s.name}, ${s.undiscovered ? "undiscovered" : s.state_name}${s.private ? ", private" : ""}`} aria-pressed={selected === s.id}>
                  <div className="nm">{s.name}</div>
                  <div className="sm">{s.group ? `${s.group} · ` : ""}{s.undiscovered ? "Undiscovered" : s.state_name}{s.private ? " · private" : ""}</div>
                  {!s.undiscovered && <Pips state={s.state} />}
                </button>); })}
          </div>
          <AddSkill attribute={d.key} />
        </div>
      </Win>
      {selected ? <div ref={(el) => { if (el && window.innerWidth <= 980) el.scrollIntoView({ behavior: "smooth", block: "start" }); }} key={selected} style={{ scrollMarginTop: 12 }}><SkillPanel id={selected} onSelect={select} /></div> : (
        <Win title="Skill" attr={d.key} className="desk"><div className="winbody"><p className="empty" style={{ margin: 0 }}>Choose a skill to see its path and its evidence.</p></div></Win>
      )}
    </div>
  );
}

function AddSkill({ attribute, parentId }: { attribute: AttrKey; parentId?: string }) {
  const [name, setName] = useState("");
  const [open, setOpen] = useState(false);
  const refresh = useRefreshAll();
  const toast = useToast();
  const add = async () => {
    try { await api("/skills", { method: "POST", body: { attribute, name: name.trim(), parent_id: parentId ?? null } }); setName(""); setOpen(false); refresh(); toast(parentId ? "Specialisation added." : "Skill added."); }
    catch (e) { toast(issues(e), true); }
  };
  if (!open) return <button type="button" className="btn ghost sm" onClick={() => setOpen(true)}>{parentId ? "Add specialisation" : "Add your own skill"}</button>;
  return (
    <div className="row" style={{ flexWrap: "nowrap" }}>
      <input type="text" aria-label={parentId ? "Specialisation name" : "Skill name"} value={name} maxLength={60} autoFocus onChange={(e) => setName(e.target.value)}
        onKeyDown={(e) => { if (e.key === "Enter" && name.trim().length >= 2) void add(); }} placeholder={parentId ? "e.g. Graphs" : "e.g. Public speaking"} />
      <button type="button" className="btn sm" disabled={name.trim().length < 2} onClick={add}>Add</button>
      <button type="button" className="btn ghost sm" onClick={() => setOpen(false)}>Cancel</button>
    </div>
  );
}

function SkillPanel({ id, onSelect }: { id: string; onSelect: (id: string) => void }) {
  const s = useSkill(id);
  const refresh = useRefreshAll();
  const toast = useToast();
  const flow = useQuestFlow();
  const nav = useNavigate();
  const [rename, setRename] = useState<string | null>(null);
  if (s.isLoading || !s.data) return <Win title="Skill"><div className="loading">{s.error ? issues(s.error) : "Loading…"}</div></Win>;
  const k = s.data;
  const call = async (fn: () => Promise<unknown>, msg: string) => { try { await fn(); refresh(); toast(msg); setRename(null); } catch (e) { toast(issues(e), true); } };
  const patch = (body: Record<string, unknown>, msg: string) => call(() => api(`/skills/${k.id}`, { method: "PATCH", body }), msg);
  const move = (to: AttrKey) => call(async () => { nav(`/lanes/${k.attribute}`, { replace: true }); await api("/lanes/moves", { method: "POST", body: { skill_id: k.id, to } }); nav(`/lanes/${to}`); }, `${k.name} moved to ${ATTR[to].name}.`);
  return (
    <Win title={k.parent_id ? "Specialisation" : "Skill"} attr={k.attribute} aside={k.sensitive ? "Sensitive" : k.private ? "Private" : undefined}>
      <div className="winbody stack">
        <div>
          {rename === null ? <h2 className="h2">{k.name}</h2> : (
            <div className="row" style={{ flexWrap: "nowrap" }}><input type="text" aria-label="Skill name" value={rename} maxLength={60} onChange={(e) => setRename(e.target.value)} />
              <button type="button" className="btn sm" disabled={rename.trim().length < 2} onClick={() => patch({ name: rename.trim() }, "Renamed.")}>Save</button></div>)}
          <div className="row small" style={{ marginTop: 6 }}><Pips state={k.state} /><span>{k.undiscovered ? "Undiscovered" : k.state_name}</span></div>
          {k.parent_id && <button type="button" className="linkb small" onClick={() => onSelect(k.parent_id!)}>Back to the skill it belongs to</button>}
        </div>
        {k.sensitive && <div className="banner">A wellbeing practice, not a diagnosis. Kept out of AI, reports and shared screens unless you turn it on in Player.</div>}
        {k.ladder && <div className="ladder" aria-label="The path of this skill">{k.ladder.slice(1).map((st) => (
          <div key={st.state} className={`st ${st.state < k.state ? "past" : st.state === k.state ? "cur" : st.state === k.state + 1 ? "next" : ""}`}><span className="dot" />
            <span><b>{st.name}</b><span className="tiny dim"> · {st.hint}</span></span><span className="tiny">{st.state === k.state ? "Now" : st.state === k.state + 1 ? "Next" : ""}</span></div>))}</div>}
        {k.next_rule && !k.undiscovered && <div><div className="small"><b>Next: {k.next_rule.target}</b></div><Bar fraction={k.next_rule.fraction} attr={k.attribute} /><div className="tiny dim" style={{ marginTop: 4 }}>{k.next_rule.rule} ({k.next_rule.have} of {k.next_rule.need})</div></div>}
        {k.evidence && k.evidence.length > 0 ? <div className="field"><span className="label">Evidence</span><div>{k.evidence.slice(0, 8).map((e) => (
          <div className="ev" key={e.id}><span className="when">{fmtDate(e.date)}</span><span>{e.kind === "quest" ? (e.outcome === "partial" ? "Quest, partly" : "Quest cleared") : e.kind === "reflection" ? "Your own note" : cap(e.kind)}{e.note ? <span className="dim"> · {e.note}</span> : null}</span>
            <span className={`tag ${e.verified ? "good" : ""}`}>{e.verified ? "Verified" : "Self-reported"}</span></div>))}</div></div>
          : <p className="empty" style={{ margin: 0 }}>Clear one quest here and this skill wakes up.</p>}
        <div><button type="button" className="btn sm" onClick={() => flow.create({ attribute: k.attribute, skill_id: k.id })}>Add a quest for this</button></div>
        {!k.parent_id && <div className="field"><span className="label">Move to another lane</span><div className="row">{ATTR_ORDER.filter((a) => a !== k.attribute).map((a) =>
          <button key={a} type="button" className="chip" onClick={() => move(a)}><Glyph k={a} size={14} />{ATTR[a].name}</button>)}</div></div>}
        <details className="personal quiet"><summary>More</summary><div className="stack" style={{ paddingTop: 6 }}>
          {!k.parent_id && !k.pattern_only && <div className="field"><span className="label">Specialisations</span>
            {(k.children ?? []).length > 0 && <div className="specs">{k.children!.map((c) => (
              <button key={c.id} type="button" className="spec" onClick={() => onSelect(c.id)}><span>{c.name}</span><span className="row" style={{ gap: 6 }}><Pips state={c.state} /><span className="tiny dim">{c.state_name}</span></span></button>))}</div>}
            <AddSkill attribute={k.attribute} parentId={k.id} /></div>}
          {!k.pattern_only && !k.undiscovered && <EvidenceForm skill={k} />}
          {k.history && k.history.length > 0 && <div className="field"><span className="label">How it grew</span>{k.history.map((h, i) => <div key={i} className="tiny dim">{fmtDate(h.at)}: {h.from} → {h.to}. {h.reason}</div>)}</div>}
          <div className="row">{rename === null && <button type="button" className="btn sm" onClick={() => setRename(k.name)}>Rename</button>}
            {!k.pattern_only && <button type="button" className="btn sm" onClick={() => patch({ private: !k.private }, k.private ? "Visible on summaries again." : "Private now. Hidden from summaries and the wall display.")}>{k.private ? "Make visible" : "Make private"}</button>}
            {k.custom && <button type="button" className="btn sm" onClick={() => patch({ archived: true }, "Put away.")}>Put away</button>}</div></div></details>
      </div>
    </Win>
  );
}

function EvidenceForm({ skill }: { skill: Skill }) {
  const [open, setOpen] = useState(false);
  const [kind, setKind] = useState<"measurement" | "reflection" | "proof">("measurement");
  const [note, setNote] = useState("");
  const [outcome, setOutcome] = useState<"cleared" | "partial" | "not_cleared">("cleared");
  const [difficulty, setDifficulty] = useState(2);
  const refresh = useRefreshAll();
  const toast = useToast();
  if (!open) return <div><button type="button" className="btn sm" onClick={() => setOpen(true)}>Add evidence of your own</button></div>;
  const save = async () => {
    try { await api(`/skills/${skill.id}/evidence`, { method: "POST", body: { kind, note: note.trim(), outcome, difficulty } }); refresh(); setOpen(false); setNote(""); toast("Added."); }
    catch (e) { toast(issues(e), true); }
  };
  return (
    <div className="banner stack" style={{ gap: 10 }}>
      <Seg label="Evidence kind" value={kind} onChange={setKind} options={[{ value: "measurement", label: "Measurement" }, { value: "reflection", label: "Reflection" }, { value: "proof", label: "Proof" }]} />
      <div className="field"><label htmlFor="evn">What happened?</label><textarea id="evn" value={note} maxLength={2000} style={{ minHeight: 60 }} onChange={(e) => setNote(e.target.value)} placeholder="e.g. Ran 5 km in 31:20" /></div>
      <div className="row"><Seg label="Outcome" value={outcome} onChange={setOutcome} options={[{ value: "cleared", label: "Cleared" }, { value: "partial", label: "Partly" }]} />
        <Seg label="Difficulty" value={difficulty} onChange={setDifficulty} options={[1, 2, 3, 4, 5].map((n) => ({ value: n, label: `D${n}` }))} /></div>
      <div className="row"><button type="button" className="btn primary sm" disabled={note.trim().length < 3} onClick={save}>Log it</button><button type="button" className="btn ghost sm" onClick={() => setOpen(false)}>Cancel</button></div>
    </div>
  );
}

/* ---------------------------------------------------------------- quests & goals */

function QuestsAndGoals({ d }: { d: AttributeDetail }) {
  return (
    <div className="stack">
      <Win title={`Quests in ${d.name}`} attr={d.key}>{d.quests.length ? <div className="qlist">{d.quests.map((q) => <QuestRow key={q.id} q={q} showDate note={q.in_library ? "in your library" : undefined} />)}</div>
        : <div className="winbody"><p className="empty" style={{ margin: 0 }}>Nothing planned here right now.</p></div>}</Win>
      {d.goals.length > 0 && <Win title="Main quests" attr={d.key}><div className="winbody stack" style={{ gap: 10 }}>{d.goals.map((g) => (
        <Link key={g.id} to={`/path/${g.id}`} className="banner" style={{ ...acStyle(d.key), color: "inherit", textDecoration: "none", display: "block" }}><b>{g.title}</b>
          <div className="prog" role="img" aria-label={`${g.progress.done} of ${g.progress.total} milestones`}>{g.milestones.map((m) => <i key={m.id} className={m.done_at ? "on" : ""} />)}</div></Link>))}</div></Win>}
    </div>
  );
}

export function LogList({ items }: { items: LogEntry[] }) {
  if (!items.length) return <p className="empty" style={{ margin: 0 }}>Every decision Ascend makes for you is written here, with its reasons.</p>;
  return (
    <div className="log">
      {items.map((l) => (
        <div className="logi" key={l.id} style={acStyle(l.attribute)}>
          <div className="tiny faint mono">{fmtDate(l.at)}<br />{new Date(l.at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</div>
          <div>
            <div className="what">{l.attribute && <Glyph k={l.attribute} size={14} />} {l.title}</div>
            {l.change && <div className="chg">{l.change}</div>}
            {l.reasons.length > 0 && <ul>{l.reasons.map((r, i) => <li key={i}>{r}</li>)}</ul>}
            {l.expected && <div className="tiny dim" style={{ marginTop: 4 }}>{l.expected}</div>}
            
          </div>
        </div>))}
    </div>
  );
}
