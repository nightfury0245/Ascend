import { useState } from "react";
import { api, issues } from "../api/client";
import { useCatalogue } from "../api/hooks";
import type { AttrKey, Me, Priority } from "../api/types";
import { ATTR_ORDER } from "../api/types";
import { BlockRow, DEFAULT_BLOCKS, type BlockDraft } from "../components/BlocksEditor";
import { ATTR, Glyph, Seg, acStyle } from "../components/ui";

const VALUES = ["Craft", "Freedom", "Family", "Health", "Growth", "Security", "Adventure", "Service", "Creativity", "Integrity", "Faith", "Community"];
const PRIOS: { value: Priority; label: string }[] = [{ value: "focus", label: "Focus" }, { value: "grow", label: "Grow" }, { value: "maintain", label: "Maintain" }, { value: "dormant", label: "Dormant" }];
const STARTS = [{ value: 0, label: "New to it" }, { value: 1, label: "Know the idea" }, { value: 2, label: "With help" }, { value: 3, label: "On my own" }];

interface GoalDraft { title: string; attribute: AttrKey; skill_key: string; priority: string; target_date: string; serves_value: string; milestones: string; specialisations: string }
const emptyGoal = (attribute: AttrKey = "wealth"): GoalDraft => ({ title: "", attribute, skill_key: "", priority: "high", target_date: "", serves_value: "", milestones: "", specialisations: "" });

export default function Onboarding({ me, onDone }: { me: Me; onDone: () => Promise<void> }) {
  const cat = useCatalogue();
  const [step, setStep] = useState(0);
  const [statement, setStatement] = useState("");
  const [values, setValues] = useState<string[]>([]);
  const [customValue, setCustomValue] = useState("");
  const [aspiration, setAspiration] = useState("");
  const [prios, setPrios] = useState<Record<AttrKey, Priority>>({ health: "grow", wealth: "grow", wisdom: "grow", connection: "grow", character: "grow", contribution: "grow" });
  const [areas, setAreas] = useState<Record<string, number | null>>({});   // "attr:skill" → claimed state
  const [goals, setGoals] = useState<GoalDraft[]>([emptyGoal()]);
  const [weekday, setWeekday] = useState(90);
  const [weekend, setWeekend] = useState(180);
  const [wake, setWake] = useState("07:00");
  const [sleep, setSleep] = useState("23:30");
  const [windowPref, setWindowPref] = useState<"morning" | "evening" | "any">("evening");
  const [blocks, setBlocks] = useState<BlockDraft[]>(DEFAULT_BLOCKS);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [suggesting, setSuggesting] = useState<number | null>(null);

  const N = 7;
  const focusCount = Object.values(prios).filter((p) => p === "focus").length;
  const setPrio = (k: AttrKey, p: Priority) => {
    if (p === "focus" && prios[k] !== "focus" && focusCount >= 2) { setError("Two Focus attributes at most. Move one to Grow first."); return; }
    setError(null);
    setPrios({ ...prios, [k]: p });
  };
  const toggleArea = (key: string) => setAreas((a) => { const n = { ...a }; if (key in n) delete n[key]; else n[key] = null; return n; });
  const toggleValue = (v: string) => setValues((vs) => vs.includes(v) ? vs.filter((x) => x !== v) : vs.length >= 3 ? vs : [...vs, v]);
  const skillsOf = (k: AttrKey) => cat.data?.attributes.find((a) => a.key === k)?.skills.filter((s) => !s.pattern_only) ?? [];

  const suggest = async (i: number) => {
    const g = goals[i];
    if (g.title.trim().length < 5) { setError("Describe the goal in a few words first."); return; }
    setSuggesting(i);
    try {
      const r = await api<{ source: string; proposal: { attribute: AttrKey; skill_key: string; milestones: string[] } }>("/ai/goal-proposal", { method: "POST", body: { text: g.title } });
      const next = [...goals];
      next[i] = { ...g, attribute: r.proposal.attribute, skill_key: r.proposal.skill_key, milestones: g.milestones || r.proposal.milestones.join("\n") };
      setGoals(next);
      setError(null);
    } catch (e) { setError(issues(e)); } finally { setSuggesting(null); }
  };

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      const sleepBlocks = blocks.some((b) => b.category === "sleep") ? [] : [{ label: "Sleep", category: "sleep", start_time: sleep, end_time: wake, days_of_week: [0, 1, 2, 3, 4, 5, 6] }];
      const body = {
        display_name: me.display_name, timezone: me.timezone,
        north_star: { statement, values, aspiration: aspiration || null },
        priorities: prios,
        capacity: { weekday_minutes: weekday, weekend_minutes: weekend, wake_time: wake, sleep_time: sleep, preferred_window: windowPref },
        protected_blocks: [...blocks.filter((b) => b.label.trim() && b.start_time !== b.end_time && b.days_of_week.length), ...sleepBlocks]
          .map(({ label, category, start_time, end_time, days_of_week }) => ({ label, category, start_time, end_time, days_of_week })),
        development_areas: Object.entries(areas).map(([k, v]) => { const [attribute, skill_key] = k.split(":"); return { attribute, skill_key, claimed_state: v }; }),
        goals: goals.filter((g) => g.title.trim()).map((g) => ({
          title: g.title.trim(), attribute: g.attribute, skill_key: g.skill_key || null, priority: g.priority,
          target_date: g.target_date || null, serves_value: g.serves_value || null,
          milestones: g.milestones.split("\n").map((s) => s.trim()).filter(Boolean),
          specialisations: g.specialisations.split(",").map((s) => s.trim()).filter(Boolean),
        })),
      };
      await api("/onboarding/complete", { method: "POST", body });
      await onDone();
    } catch (e) { setError(issues(e)); setBusy(false); }
  };

  const canNext = step !== 1 || (statement.trim().length >= 3 && values.length >= 1);
  const steps = <div className="steps" aria-hidden="true">{Array.from({ length: N }, (_, i) => <i key={i} className={i <= step ? "on" : ""} />)}</div>;
  const nav = (
    <div className="row" style={{ marginTop: 8 }}>
      {step < N - 1 && <button className="btn primary lg" type="button" disabled={!canNext} onClick={() => { setError(null); setStep(step + 1); }}>{step === 0 ? "Begin" : "Continue"}</button>}
      {step === N - 1 && <button className="btn primary lg" type="button" disabled={busy} onClick={submit}>{busy ? "Registering…" : "Register me"}</button>}
      {step > 0 && <button className="btn ghost" type="button" onClick={() => setStep(step - 1)}>Back</button>}
    </div>
  );

  let body;
  if (step === 0) body = (
    <>
      <div className="mono small" style={{ color: "var(--accent)" }}>[System] Player registered: {me.display_name}.</div>
      <h1 className="h1" style={{ fontSize: "clamp(32px,5vw,52px)" }}>You are the Player.<br />This is your System.</h1>
      <p className="lede">It develops you as a whole person across six attributes: Health, Wealth, Wisdom, Connection, Character and Contribution. First it needs to know where you're headed. This takes about six minutes, and you can change everything later.</p>
    </>
  );
  if (step === 1) body = (
    <>
      <h1 className="h1">What's your North Star?</h1>
      <p className="lede" style={{ margin: 0 }}>The life you're building, in a sentence. It isn't scored; it steers every quest the System suggests.</p>
      <div className="field"><label htmlFor="ns">Your North Star</label>
        <textarea id="ns" value={statement} maxLength={500} onChange={(e) => setStatement(e.target.value)} placeholder="e.g. Build a life of craft, freedom and the people I love" /></div>
      <div className="field"><span className="label">Up to three values</span>
        <div className="row">{[...VALUES, ...values.filter((v) => !VALUES.includes(v))].map((v) => <button key={v} type="button" className="chip" aria-pressed={values.includes(v)} onClick={() => toggleValue(v)}>{v}</button>)}</div>
        <div className="row"><input type="text" aria-label="Your own value" placeholder="Add your own value" value={customValue} maxLength={40} onChange={(e) => setCustomValue(e.target.value)} style={{ maxWidth: 240 }} />
          <button type="button" className="btn sm" disabled={!customValue.trim() || values.length >= 3} onClick={() => { toggleValue(customValue.trim()); setCustomValue(""); }}>Add</button></div></div>
      <div className="field"><label htmlFor="asp">In five years… (optional)</label>
        <input id="asp" type="text" value={aspiration} maxLength={1000} onChange={(e) => setAspiration(e.target.value)} placeholder="Where you'd like to be" /></div>
    </>
  );
  if (step === 2) body = (
    <>
      <h1 className="h1">Where should the System focus?</h1>
      <p className="lede" style={{ margin: 0 }}>Nobody grows everything at once. Choose up to two Focus attributes. Dormant ones get no quests and no nudges, and nothing is lost.</p>
      <div>{ATTR_ORDER.map((k) => (
        <div className="prow" key={k} style={acStyle(k)}>
          <div className="row" style={{ flexWrap: "nowrap" }}><Glyph k={k} size={20} /><div><b>{ATTR[k].name}</b><div className="tiny dim">{ATTR[k].epithet}</div></div></div>
          <Seg label={`${ATTR[k].name} priority`} value={prios[k]} options={PRIOS} onChange={(p) => setPrio(k, p)} />
        </div>))}</div>
    </>
  );
  if (step === 3) body = (
    <>
      <h1 className="h1">Choose your development areas</h1>
      <p className="lede" style={{ margin: 0 }}>Pick the skills you want to work on now; the rest stay undiscovered until you're ready. Your starting point is a self-rating, shown as unverified until quests measure it.</p>
      {ATTR_ORDER.filter((k) => prios[k] !== "dormant").map((k) => (
        <div key={k} style={acStyle(k)} className="stack">
          <div className="row"><Glyph k={k} size={16} /><b>{ATTR[k].name}</b><span className="tag">{prios[k]}</span></div>
          <div className="row">{skillsOf(k).map((s) => <button key={s.key} type="button" className="chip" aria-pressed={`${k}:${s.key}` in areas} onClick={() => toggleArea(`${k}:${s.key}`)}>{s.name}{s.private ? " (private)" : ""}</button>)}</div>
          {skillsOf(k).filter((s) => `${k}:${s.key}` in areas).map((s) => (
            <div className="prow" key={s.key}><span className="small">{s.name}</span>
              <Seg label={`${s.name} starting point`} value={areas[`${k}:${s.key}`]} options={STARTS} onChange={(v) => setAreas({ ...areas, [`${k}:${s.key}`]: v })} /></div>))}
        </div>))}
      <p className="tiny faint" style={{ margin: 0 }}>Character's Discipline, Resilience and Accountability grow from how you play, so they're always on.</p>
    </>
  );
  if (step === 4) body = (
    <>
      <h1 className="h1">Your first main quests</h1>
      <p className="lede" style={{ margin: 0 }}>Meaningful life goals, in your own words. Each belongs to one attribute and builds one skill. Optional now; add more any time.</p>
      {goals.map((g, i) => (
        <div key={i} className="stack" style={{ ...acStyle(g.attribute), borderTop: "1px solid var(--line)", paddingTop: 12, gap: 10 }}>
          <div className="field"><label htmlFor={`g${i}`}>Goal</label>
            <div className="row" style={{ flexWrap: "nowrap" }}><input id={`g${i}`} type="text" value={g.title} maxLength={160} placeholder="e.g. Run a half marathon under 2 hours"
              onChange={(e) => { const n = [...goals]; n[i] = { ...g, title: e.target.value }; setGoals(n); }} />
              <button type="button" className="btn sm" onClick={() => suggest(i)} disabled={suggesting === i}>{suggesting === i ? "…" : "Suggest structure"}</button></div></div>
          <div className="grid3">
            <div className="field"><label htmlFor={`ga${i}`}>Attribute</label>
              <select id={`ga${i}`} value={g.attribute} onChange={(e) => { const n = [...goals]; n[i] = { ...g, attribute: e.target.value as AttrKey, skill_key: "" }; setGoals(n); }}>
                {ATTR_ORDER.map((k) => <option key={k} value={k}>{ATTR[k].name}</option>)}</select></div>
            <div className="field"><label htmlFor={`gs${i}`}>Skill it builds</label>
              <select id={`gs${i}`} value={g.skill_key} onChange={(e) => { const n = [...goals]; n[i] = { ...g, skill_key: e.target.value }; setGoals(n); }}>
                <option value="">Choose…</option>{skillsOf(g.attribute).filter((s) => !s.private).map((s) => <option key={s.key} value={s.key}>{s.name}</option>)}</select></div>
            <div className="field"><label htmlFor={`gp${i}`}>Priority</label>
              <select id={`gp${i}`} value={g.priority} onChange={(e) => { const n = [...goals]; n[i] = { ...g, priority: e.target.value }; setGoals(n); }}>
                {["low", "medium", "high", "critical"].map((p) => <option key={p} value={p}>{p}</option>)}</select></div>
          </div>
          <div className="grid3">
            <div className="field"><label htmlFor={`gd${i}`}>Target date (optional)</label>
              <input id={`gd${i}`} type="date" value={g.target_date} onChange={(e) => { const n = [...goals]; n[i] = { ...g, target_date: e.target.value }; setGoals(n); }} /></div>
            <div className="field"><label htmlFor={`gv${i}`}>Serves value</label>
              <select id={`gv${i}`} value={g.serves_value} onChange={(e) => { const n = [...goals]; n[i] = { ...g, serves_value: e.target.value }; setGoals(n); }}>
                <option value="">None</option>{values.map((v) => <option key={v} value={v}>{v}</option>)}</select></div>
            <div className="field"><label htmlFor={`gx${i}`}>Specialisations (optional)</label>
              <input id={`gx${i}`} type="text" value={g.specialisations} placeholder="e.g. Graphs, System Design" onChange={(e) => { const n = [...goals]; n[i] = { ...g, specialisations: e.target.value }; setGoals(n); }} /></div>
          </div>
          <div className="field"><label htmlFor={`gm${i}`}>Milestones, one per line (optional)</label>
            <textarea id={`gm${i}`} value={g.milestones} style={{ minHeight: 64 }} onChange={(e) => { const n = [...goals]; n[i] = { ...g, milestones: e.target.value }; setGoals(n); }} /></div>
          {goals.length > 1 && <div><button type="button" className="btn ghost sm" onClick={() => setGoals(goals.filter((_, j) => j !== i))}>Remove this goal</button></div>}
        </div>))}
      <div><button type="button" className="btn sm" disabled={goals.length >= 6} onClick={() => setGoals([...goals, emptyGoal("health")])}>Add another goal</button></div>
    </>
  );
  if (step === 5) body = (
    <>
      <h1 className="h1">How much time can you give it?</h1>
      <p className="lede" style={{ margin: 0 }}>Focus time is for deliberate practice. Protected time is never scheduled over, though exercise and relationship blocks can host Health and Connection quests.</p>
      <div className="grid2">
        <div className="field"><label htmlFor="wd">Focus minutes on weekdays</label><input id="wd" type="number" min={0} max={600} value={weekday} onChange={(e) => setWeekday(Number(e.target.value))} /></div>
        <div className="field"><label htmlFor="we">Focus minutes at weekends</label><input id="we" type="number" min={0} max={900} value={weekend} onChange={(e) => setWeekend(Number(e.target.value))} /></div>
        <div className="field"><label htmlFor="wk">You wake at</label><input id="wk" type="time" value={wake} onChange={(e) => setWake(e.target.value)} /></div>
        <div className="field"><label htmlFor="sl">You go to bed at</label><input id="sl" type="time" value={sleep} onChange={(e) => setSleep(e.target.value)} /></div>
      </div>
      <div className="field"><span className="label">You focus best in the</span>
        <Seg label="Preferred focus window" value={windowPref} onChange={setWindowPref} options={[{ value: "morning", label: "Morning" }, { value: "evening", label: "Evening" }, { value: "any", label: "Any time" }]} /></div>
      <div className="field"><span className="label">Protected time</span>
        {blocks.map((b, i) => <BlockRow key={i} b={b} onChange={(nb) => setBlocks(blocks.map((x, j) => j === i ? nb : x))} onRemove={() => setBlocks(blocks.filter((_, j) => j !== i))} />)}
        <div><button type="button" className="btn sm" onClick={() => setBlocks([...blocks, { label: "Family time", category: "relationship", start_time: "18:00", end_time: "19:00", days_of_week: [5, 6] }])}>Add protected time</button></div></div>
    </>
  );
  if (step === 6) body = (
    <>
      <h1 className="h1">Ready to register</h1>
      <ul className="notes">
        <li>North Star: {statement} ({values.join(", ")})</li>
        <li>Focus: {ATTR_ORDER.filter((k) => prios[k] === "focus").map((k) => ATTR[k].name).join(" and ") || "none yet"}; Dormant: {ATTR_ORDER.filter((k) => prios[k] === "dormant").map((k) => ATTR[k].name).join(", ") || "none"}</li>
        <li>{Object.keys(areas).length} development areas awakened</li>
        <li>{goals.filter((g) => g.title.trim()).length} main quests</li>
        <li>{weekday} focus minutes on weekdays, {weekend} at weekends, {blocks.length} protected blocks</li>
      </ul>
      <p className="lede" style={{ margin: 0 }}>Everyone starts at Level 1, Rank E. Your first daily plan is generated the moment you register.</p>
    </>
  );

  return (
    <div className="center">
      <div className="card">
        {steps}
        <section className="win">
          {step > 0 && <div className="winhead"><span className="gem" /><h2>Awakening</h2><span className="aside">{step} / {N - 1}</span></div>}
          <div className="winbody stack" style={{ padding: 26 }}>
            {body}
            {error && <p className="err" role="alert">{error}</p>}
            {nav}
          </div>
        </section>
      </div>
    </div>
  );
}
