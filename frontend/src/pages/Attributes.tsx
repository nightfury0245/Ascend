import { useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, issues } from "../api/client";
import { useAttribute, useAttributes, useRefreshAll, useSkill } from "../api/hooks";
import type { AttrKey, AttributeDetail, LogEntry, Priority, Skill } from "../api/types";
import { ATTR_ORDER } from "../api/types";
import { QuestRow } from "../components/QuestRow";
import { useQuestFlow } from "../flows/QuestFlow";
import { ATTR, Bar, Glyph, LineChart, Pips, Radar, STATES, Seg, Win, acStyle, cap, fmtDate, useToast } from "../components/ui";

const PRIOS: { value: Priority; label: string }[] = [{ value: "focus", label: "Focus" }, { value: "grow", label: "Grow" }, { value: "maintain", label: "Maintain" }, { value: "dormant", label: "Dormant" }];

export default function AttributesPage() {
  const { key } = useParams();
  if (key && (ATTR_ORDER as string[]).includes(key)) return <Detail k={key as AttrKey} />;
  return <Overview />;
}

function Overview() {
  const attrs = useAttributes();
  const nav = useNavigate();
  if (attrs.isLoading) return <div className="loading">[System] Reading attributes…</div>;
  if (!attrs.data) return <div className="banner warn" role="alert">{issues(attrs.error)}</div>;
  return (
    <>
      <div className="topbar"><h1 className="h1">Attributes</h1></div>
      <p className="lede" style={{ marginTop: -8, marginBottom: 18 }}>Development (0–100) measures verified skill, not effort. Level measures effort. A Dormant attribute is a choice, not a failure.</p>
      <div className="grid-ov">
        <Win title="Balance"><div className="winbody"><Radar data={attrs.data.map((a) => ({ attribute: a.key, development: a.development, priority: a.priority }))} big onSelect={(k) => nav(`/attributes/${k}`)} /></div></Win>
        <div className="acards">
          {attrs.data.map((a) => (
            <Link key={a.key} to={`/attributes/${a.key}`} className="win acard" style={acStyle(a.key)}>
              <div className="winbody stack" style={{ gap: 8 }}>
                <div className="row" style={{ justifyContent: "space-between", flexWrap: "nowrap" }}>
                  <div className="row" style={{ flexWrap: "nowrap" }}><Glyph k={a.key} size={22} /><span className="aname">{a.name}</span></div>
                  <span className={`tag ${a.priority === "focus" ? "focus" : a.priority === "dormant" ? "dormant" : ""}`}>{cap(a.priority)}</span>
                </div>
                <div className="tiny dim">{a.epithet}</div>
                <div className="row" style={{ alignItems: "baseline" }}><span className="ascore">{a.development}</span><span className="tiny dim">development</span><span className="spacer" /><span className="mono small">Lv {a.level}</span></div>
                <Bar fraction={a.xp.into_level / Math.max(1, a.xp.for_next)} attr={a.key} />
                <div className="tiny dim">{a.evidence_this_week} evidence this week{a.neglected ? ` · quiet ${a.days_quiet ?? ""} days` : a.last_evidence ? ` · last ${fmtDate(a.last_evidence)}` : ""}</div>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </>
  );
}

function Detail({ k }: { k: AttrKey }) {
  const d = useAttribute(k);
  const all = useAttributes();
  const [tab, setTab] = useState<"skills" | "quests" | "history" | "log">("skills");
  const [params] = useSearchParams();
  useEffect(() => { if (params.get("skill")) setTab("skills"); }, [params]);
  return (
    <div style={acStyle(k)}>
      <nav className="tabs" aria-label="Attributes">
        <Link to="/attributes">All</Link>
        {ATTR_ORDER.map((a) => (
          <Link key={a} to={`/attributes/${a}`} className={a === k ? "active" : ""} style={acStyle(a)} aria-current={a === k ? "page" : undefined}>
            <Glyph k={a} size={14} />{ATTR[a].name}<b>{all.data?.find((x) => x.key === a)?.development ?? ""}</b>
          </Link>))}
      </nav>
      {d.isLoading && <div className="loading">[System] Reading {ATTR[k].name}…</div>}
      {d.error && <div className="banner warn" role="alert">{issues(d.error)}</div>}
      {d.data && <>
        <Header d={d.data} />
        <div className="tabs" role="tablist" aria-label={`${ATTR[k].name} sections`}>
          {([["skills", "Skills"], ["quests", "Quests & goals"], ["history", "History"], ["log", "System log"]] as const).map(([v, l]) =>
            <button key={v} type="button" role="tab" aria-selected={tab === v} onClick={() => setTab(v)}>{l}</button>)}
        </div>
        {tab === "skills" && <Skills d={d.data} />}
        {tab === "quests" && <QuestsAndGoals d={d.data} />}
        {tab === "history" && (
          <Win title="Development over time" attr={k}><div className="winbody">
            <LineChart label={`${ATTR[k].name} development, last 12 weeks`} series={[{ name: "Development", color: ATTR[k].color, points: d.data.history.map((h) => ({ x: h.date, y: h.development })) }]} />
            <p className="tiny dim" style={{ marginBottom: 0 }}>Recorded at the end of each day. Development only moves when skills are verified, so flat stretches are normal.</p>
          </div></Win>)}
        {tab === "log" && <Win title="System log" attr={k}><div className="winbody tight"><LogList items={d.data.log} /></div></Win>}
      </>}
    </div>
  );
}

function Header({ d }: { d: AttributeDetail }) {
  const refresh = useRefreshAll();
  const toast = useToast();
  const setPrio = async (p: Priority) => {
    try { await api(`/attributes/${d.key}`, { method: "PATCH", body: { priority: p } }); refresh(); toast(`${d.name} set to ${cap(p)}.`); }
    catch (e) { toast(issues(e), true); }
  };
  return (
    <section className="win ahead" style={acStyle(d.key)}>
      <div className="winbody row" style={{ gap: 20, alignItems: "center" }}>
        <div className="abig"><Glyph k={d.key} size={28} /></div>
        <div style={{ flex: "1 1 220px" }}>
          <h1 className="h1">{d.name}</h1>
          <div className="dim small">{d.epithet}</div>
          {d.pattern_based && <div className="tiny faint" style={{ marginTop: 4 }}>Character grows from how you play: showing up, coming back after a miss, and following through. It can't be farmed with quests.</div>}
        </div>
        <div className="astat"><div className="k">Development</div><div className="v">{d.development}</div></div>
        <div className="astat"><div className="k">Level</div><div className="v">{d.level}</div><div className="tiny dim num">{d.xp.into_level}/{d.xp.for_next} XP</div></div>
        <div className="field"><span className="label">Priority</span><Seg label={`${d.name} priority`} value={d.priority} options={PRIOS} onChange={setPrio} /></div>
      </div>
    </section>
  );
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
      <Win title="Skill constellation" attr={d.key} aside={`${tops.filter((s) => !s.undiscovered).length} of ${tops.length} awakened`}>
        <div className="winbody treewrap">
          <div className="constel" role="group" aria-label={`${d.name} skills`}>
            <svg className="links" aria-hidden="true">
              {tops.map((s, i) => { const a = -Math.PI / 2 + (i * 2 * Math.PI) / n;
                return <line key={s.id} x1="50%" y1="50%" x2={`${50 + 38 * Math.cos(a)}%`} y2={`${50 + 40 * Math.sin(a)}%`} className={s.state > 0 ? "lit" : ""} />; })}
            </svg>
            <div className="ccore"><div><Glyph k={d.key} size={20} /><span className="num">{d.development}</span></div></div>
            {tops.map((s, i) => { const a = -Math.PI / 2 + (i * 2 * Math.PI) / n;
              return (
                <button key={s.id} type="button" className={`node ${s.undiscovered ? "undis" : ""} ${s.private ? "priv" : ""} ${s.near ? "near" : ""} ${selected === s.id ? "sel" : ""}`}
                  style={{ left: `${50 + 38 * Math.cos(a)}%`, top: `${50 + 40 * Math.sin(a)}%` }} onClick={() => select(s.id)}
                  aria-label={`${s.name}, ${s.undiscovered ? "undiscovered" : s.state_name}${s.private ? ", private" : ""}`} aria-pressed={selected === s.id}>
                  <div className="nm">{s.name}</div>
                  <div className="sm">{s.undiscovered ? "Undiscovered" : s.state_name}{s.children?.length ? ` · ${s.children.length} spec.` : ""}</div>
                  {!s.undiscovered && <Pips state={s.state} />}
                </button>); })}
          </div>
          <AddSkill attribute={d.key} />
        </div>
      </Win>
      {selected ? <div ref={(el) => { if (el && window.innerWidth <= 980) el.scrollIntoView({ behavior: "smooth", block: "start" }); }} key={selected} style={{ scrollMarginTop: 12 }}><SkillPanel id={selected} onSelect={select} /></div> : (
        <Win title="Skill" attr={d.key}><div className="winbody"><p className="empty" style={{ margin: 0 }}>Choose a skill to see its ladder, the rule for the next state and its evidence.</p></div></Win>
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
  const [rename, setRename] = useState<string | null>(null);
  if (s.isLoading || !s.data) return <Win title="Skill"><div className="loading">{s.error ? issues(s.error) : "Loading…"}</div></Win>;
  const k = s.data;
  const patch = async (body: Record<string, unknown>, msg: string) => {
    try { await api(`/skills/${k.id}`, { method: "PATCH", body }); refresh(); toast(msg); setRename(null); } catch (e) { toast(issues(e), true); }
  };
  return (
    <Win title={k.parent_id ? "Specialisation" : "Skill"} attr={k.attribute} aside={k.private ? "Private" : undefined}>
      <div className="winbody stack">
        <div>
          {rename === null ? <h2 className="h2">{k.name}</h2> : (
            <div className="row" style={{ flexWrap: "nowrap" }}><input type="text" aria-label="Skill name" value={rename} maxLength={60} onChange={(e) => setRename(e.target.value)} />
              <button type="button" className="btn sm" disabled={rename.trim().length < 2} onClick={() => patch({ name: rename.trim() }, "Renamed.")}>Save</button></div>)}
          <div className="row small" style={{ marginTop: 4 }}><Pips state={k.state} /><span>{k.undiscovered ? "Undiscovered" : k.state_name}</span>
            {k.claimed_state !== null && k.claimed_state > k.state && <span className="tiny dim">· self-rated {STATES[k.claimed_state]} (unverified)</span>}</div>
          {k.parent_id && <button type="button" className="btn ghost sm" style={{ padding: 0, marginTop: 4 }} onClick={() => onSelect(k.parent_id!)}>← Parent skill</button>}
        </div>
        {k.undiscovered && <div className="banner">This skill hasn't been awakened. Awaken it to start receiving quests and evidence for it.
          <div style={{ marginTop: 8 }}><button type="button" className="btn primary sm" onClick={() => patch({ awakened: true }, `${k.name} awakened.`)}>Awaken</button></div></div>}
        {k.next_rule && !k.undiscovered && (
          <div>
            <div className="small"><b>Next: {k.next_rule.target}</b></div>
            <Bar fraction={k.next_rule.fraction} attr={k.attribute} />
            <div className="tiny dim" style={{ marginTop: 4 }}>{k.next_rule.rule} ({k.next_rule.have}/{k.next_rule.need})</div>
          </div>)}
        {k.ladder && (
          <div className="ladder" aria-label="Skill ladder">
            {k.ladder.slice(1).map((st) => (
              <div key={st.state} className={`st ${st.state < k.state ? "past" : st.state === k.state ? "cur" : st.state === k.state + 1 ? "next" : ""}`}>
                <span className="dot" /><span><b>{st.name}</b><span className="tiny dim"> · {st.hint}</span></span>
                <span className="tiny">{st.state === k.state ? "Now" : st.state === k.state + 1 ? "Next" : ""}</span>
              </div>))}
          </div>)}
        {!k.parent_id && !k.pattern_only && (
          <div className="field"><span className="label">Specialisations</span>
            {(k.children ?? []).length > 0 && <div className="specs">{k.children!.map((c) => (
              <button key={c.id} type="button" className="spec" onClick={() => onSelect(c.id)}><span>{c.name}</span><span className="row" style={{ gap: 6 }}><Pips state={c.state} /><span className="tiny dim">{c.state_name}</span></span></button>))}</div>}
            <AddSkill attribute={k.attribute} parentId={k.id} />
          </div>)}
        {!k.pattern_only && !k.undiscovered && <EvidenceForm skill={k} />}
        <div className="field"><span className="label">Evidence ledger</span>
          {k.evidence && k.evidence.length > 0 ? (
            <div>{k.evidence.slice(0, 15).map((e) => (
              <div className="ev" key={e.id}><span className="when">{fmtDate(e.date)}</span>
                <span>{cap(e.kind)}{e.outcome ? ` · ${e.outcome.replace("_", " ")}` : ""}{e.difficulty ? ` · D${e.difficulty}` : ""}{e.help && e.help !== "none" ? ` · ${e.help}` : ""}{e.note ? <span className="dim"> · {e.note}</span> : null}</span>
                <span className={`tag ${e.verified ? "good" : ""}`}>{e.verified ? "Verified" : "Self-reported"}</span></div>))}</div>
          ) : <p className="empty" style={{ margin: 0 }}>No evidence yet. Quests that build this skill add it automatically.</p>}
        </div>
        {k.history && k.history.length > 0 && <div className="field"><span className="label">State changes</span>
          {k.history.map((h, i) => <div key={i} className="tiny dim">{fmtDate(h.at)}: {h.from} → {h.to}. {h.reason}</div>)}</div>}
        <div className="row">
          {!k.pattern_only && !k.undiscovered && <button type="button" className="btn sm" onClick={() => flow.create({ attribute: k.attribute, skill_id: k.id })}>Add a quest for this</button>}
          <span className="spacer" />
          {rename === null && <button type="button" className="btn ghost sm" onClick={() => setRename(k.name)}>Rename</button>}
          {!k.pattern_only && <button type="button" className="btn ghost sm" onClick={() => patch({ private: !k.private }, k.private ? "Visible on summaries again." : "Now private. Hidden from summaries and the wall display.")}>{k.private ? "Make visible" : "Make private"}</button>}
          {k.custom && <button type="button" className="btn ghost sm" onClick={() => patch({ archived: true }, "Archived.")}>Archive</button>}
        </div>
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
  if (!open) return <div><button type="button" className="btn sm" onClick={() => setOpen(true)}>Log evidence outside a quest</button></div>;
  const save = async () => {
    try { await api(`/skills/${skill.id}/evidence`, { method: "POST", body: { kind, note: note.trim(), outcome, difficulty } }); refresh(); setOpen(false); setNote(""); toast("Evidence logged. Self-reported evidence counts, but trials and proofs verify."); }
    catch (e) { toast(issues(e), true); }
  };
  return (
    <div className="banner stack" style={{ gap: 10 }}>
      <Seg label="Evidence kind" value={kind} onChange={setKind} options={[{ value: "measurement", label: "Measurement" }, { value: "reflection", label: "Reflection" }, { value: "proof", label: "Proof" }]} />
      <div className="field"><label htmlFor="evn">What happened?</label><textarea id="evn" value={note} maxLength={2000} style={{ minHeight: 60 }} onChange={(e) => setNote(e.target.value)} placeholder="e.g. Ran 5 km in 31:20" /></div>
      <div className="row"><Seg label="Outcome" value={outcome} onChange={setOutcome} options={[{ value: "cleared", label: "Cleared" }, { value: "partial", label: "Partly" }, { value: "not_cleared", label: "Not yet" }]} />
        <Seg label="Difficulty" value={difficulty} onChange={setDifficulty} options={[1, 2, 3, 4, 5].map((n) => ({ value: n, label: `D${n}` }))} /></div>
      <div className="row"><button type="button" className="btn primary sm" disabled={note.trim().length < 3} onClick={save}>Log it</button><button type="button" className="btn ghost sm" onClick={() => setOpen(false)}>Cancel</button></div>
    </div>
  );
}

/* ---------------------------------------------------------------- quests & goals */

function QuestsAndGoals({ d }: { d: AttributeDetail }) {
  const flow = useQuestFlow();
  return (
    <div className="grid-side">
      <Win title="Open quests" attr={d.key} aside={<button type="button" className="btn sm" onClick={() => flow.create({ attribute: d.key, scheduled_date: null })}>Add quest</button>}>
        {d.quests.length ? <div className="qlist">{d.quests.map((q) => <QuestRow key={q.id} q={q} showDate note={q.scheduled_date ? undefined : "In pool"} />)}</div>
          : <div className="winbody"><p className="empty" style={{ margin: 0 }}>No open quests in {d.name}.</p></div>}
      </Win>
      <Win title="Main quests" attr={d.key} aside={<Link to="/quests/main">All main quests</Link>}>
        <div className="winbody stack" style={{ gap: 10 }}>
          {d.goals.length === 0 && <p className="empty" style={{ margin: 0 }}>No main quests here yet.</p>}
          {d.goals.map((g) => (
            <Link key={g.id} to={`/quests/main?goal=${g.id}`} className="banner" style={{ ...acStyle(d.key), color: "inherit", textDecoration: "none", display: "block" }}>
              <div className="row" style={{ justifyContent: "space-between" }}><b>{g.title}</b><span className="tag">{cap(g.status)}</span></div>
              <div className="prog" aria-label={`${g.progress.done} of ${g.progress.total} milestones`}>{g.milestones.map((m) => <i key={m.id} className={m.done_at ? "on" : ""} />)}</div>
              <div className="tiny dim">{g.progress.done}/{g.progress.total} milestones{g.target_date ? ` · due ${fmtDate(g.target_date)}` : ""}{g.serves_value ? ` · serves ${g.serves_value}` : ""}</div>
            </Link>))}
        </div>
      </Win>
    </div>
  );
}

export function LogList({ items }: { items: LogEntry[] }) {
  if (!items.length) return <p className="empty" style={{ margin: 0 }}>Nothing logged yet. The System records every decision it makes about you here, with its reasons.</p>;
  return (
    <div className="log">
      {items.map((l) => (
        <div className="logi" key={l.id} style={acStyle(l.attribute)}>
          <div className="tiny faint mono">{fmtDate(l.at)}<br />{new Date(l.at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</div>
          <div>
            <div className="what">{l.attribute && <Glyph k={l.attribute} size={14} />} {l.title}</div>
            {l.change && <div className="chg">{l.change}</div>}
            {l.reasons.length > 0 && <ul>{l.reasons.map((r, i) => <li key={i}>{r}</li>)}</ul>}
            {l.expected && <div className="tiny dim" style={{ marginTop: 4 }}>Expected: {l.expected}</div>}
            <div className="tiny faint">{l.source === "ai" ? "Suggested by AI, applied by rules" : "Rule-based"}</div>
          </div>
        </div>))}
    </div>
  );
}
