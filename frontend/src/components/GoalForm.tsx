import { useState } from "react";
import { ApiError, api, issues } from "../api/client";
import { useCatalogue, useRefreshAll } from "../api/hooks";
import type { AttrKey, Goal } from "../api/types";
import { ATTR_ORDER } from "../api/types";
import { ATTR, Seg, Win, cap, useToast } from "./ui";

const SIZES = [120, 300, 480];
const sizeLabel = (m: number) => (m < 60 ? `${m} min` : `${Math.round(m / 60)} h`);

/** A main quest: what, in which lane, and the steps on the way. Everything else is optional and out of the way. */
export function GoalForm({ goal, onDone, onCancel }: { goal?: Goal; onDone: (g: Goal) => void; onCancel: () => void }) {
  const cat = useCatalogue();
  const refresh = useRefreshAll();
  const toast = useToast();
  const [f, setF] = useState({ title: goal?.title ?? "", attribute: (goal?.attribute ?? "") as AttrKey | "", skill_key: "", why: goal?.why ?? "", description: goal?.description ?? "",
    priority: goal?.priority ?? "medium", target_date: goal?.target_date ?? "", specialisations: "", has_finish: goal?.has_finish ?? true });
  const [steps, setSteps] = useState<{ title: string; minutes: number }[]>(goal ? [] : [{ title: "", minutes: 120 }]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = <K extends keyof typeof f>(k: K, v: (typeof f)[K]) => setF((x) => ({ ...x, [k]: v }));
  const skills = cat.data?.attributes.find((a) => a.key === f.attribute)?.skills.filter((s) => !s.pattern_only && !s.private) ?? [];
  const suggest = async () => {
    setErr(null);
    try {
      const { proposal: p } = await api<{ proposal: { attribute: AttrKey; skill_key: string; milestones: string[] } }>("/ai/goal-proposal", { method: "POST", body: { text: f.title, attribute_hint: f.attribute || null } });
      setF((x) => ({ ...x, attribute: p.attribute, skill_key: p.skill_key }));
      setSteps((old) => old.some((s) => s.title.trim()) ? old : p.milestones.map((title, i) => ({ title, minutes: SIZES[Math.min(i, 2)] })));
    } catch (e) { setErr(issues(e)); }
  };
  const save = async () => {
    if (!goal && !f.attribute) { setErr("Pick the lane it belongs to."); return; }
    setBusy(true); setErr(null);
    const common = { title: f.title.trim(), why: f.why.trim() || null, description: f.description.trim() || null, priority: f.priority, has_finish: f.has_finish };
    const kept = steps.filter((s) => s.title.trim());
    try {
      const g = goal
        ? await api<Goal>(`/goals/${goal.id}`, { method: "PATCH", ifMatch: goal.version, body: { ...common, ...(f.target_date ? { target_date: f.target_date } : { clear_target_date: true }) } })
        : await api<Goal>("/goals", { method: "POST", body: { ...common, attribute: f.attribute, skill_key: f.skill_key || null, target_date: f.target_date || null,
          milestones: kept.map((s) => s.title.trim()), milestone_minutes: kept.map((s) => s.minutes), specialisations: f.specialisations.split(",").map((s) => s.trim()).filter(Boolean) } });
      refresh(); toast(goal ? "Saved." : "Your main quest is set."); onDone(g);
    } catch (e) { setErr(e instanceof ApiError && e.code === "version_conflict" ? "This goal changed on another device. Close and open it again." : issues(e)); setBusy(false); }
  };
  return (
    <Win title={goal ? "Edit main quest" : "New main quest"} attr={f.attribute || null}>
      <div className="winbody stack">
        <div className="field"><label htmlFor="gt">What are you heading for?</label>
          <input id="gt" type="text" value={f.title} maxLength={160} onChange={(e) => set("title", e.target.value)} placeholder="For example: play three songs for my family" /></div>
        {!goal && <>
          <div className="grid2">
            <div className="field"><label htmlFor="gat">Lane</label><select id="gat" value={f.attribute} onChange={(e) => setF((x) => ({ ...x, attribute: e.target.value as AttrKey, skill_key: "" }))}>
              <option value="">Choose…</option>{ATTR_ORDER.map((k) => <option key={k} value={k}>{ATTR[k].name}</option>)}</select></div>
            <div className="field"><label htmlFor="gsk">Skill it builds (optional)</label><select id="gsk" value={f.skill_key} disabled={!f.attribute} onChange={(e) => set("skill_key", e.target.value)}>
              <option value="">None in particular</option>{skills.map((s) => <option key={s.key} value={s.key}>{s.name}</option>)}</select></div></div>
          <div className="field"><span className="label">Steps on the way, with a rough size</span>
            {steps.map((s, i) => <div key={i} className="row" style={{ flexWrap: "nowrap" }}>
              <input type="text" aria-label={`Step ${i + 1}`} value={s.title} maxLength={160} placeholder={i ? "Then…" : "First…"} onChange={(e) => setSteps(steps.map((x, j) => (j === i ? { ...x, title: e.target.value } : x)))} />
              <select aria-label={`Size of step ${i + 1}`} value={s.minutes} style={{ width: 88, flex: "none" }} onChange={(e) => setSteps(steps.map((x, j) => (j === i ? { ...x, minutes: Number(e.target.value) } : x)))}>
                {[60, 120, 300, 480, 900, 1800].map((m) => <option key={m} value={m}>{sizeLabel(m)}</option>)}</select></div>)}
            <div className="row"><button type="button" className="btn sm" onClick={() => setSteps([...steps, { title: "", minutes: 300 }])}>Add a step</button>
              <button type="button" className="btn ghost sm" disabled={f.title.trim().length < 5} onClick={suggest}>Suggest steps</button></div></div>
        </>}
        <div className="field"><span className="label">Does it have a finish line?</span>
          <Seg label="Finish line" value={f.has_finish ? "yes" : "no"} onChange={(v) => set("has_finish", v === "yes")} options={[{ value: "yes", label: "Yes" }, { value: "no", label: "No, it’s ongoing" }]} /></div>
        <details className="personal quiet"><summary>More</summary><div className="stack" style={{ paddingTop: 6 }}>
          <div className="field"><label htmlFor="gw">Why it matters to you</label><input id="gw" type="text" value={f.why} maxLength={1000} onChange={(e) => set("why", e.target.value)} /></div>
          <div className="grid2">
            <div className="field"><label htmlFor="gpr">Importance</label><select id="gpr" value={f.priority} onChange={(e) => set("priority", e.target.value)}>{["low", "medium", "high", "critical"].map((p) => <option key={p} value={p}>{cap(p)}</option>)}</select></div>
            <div className="field"><label htmlFor="gtd">A date you have in mind</label><input id="gtd" type="date" value={f.target_date} onChange={(e) => set("target_date", e.target.value)} /></div></div>
          {!goal && <div className="field"><label htmlFor="gsp">Specialisations, separated by commas</label><input id="gsp" type="text" value={f.specialisations} onChange={(e) => set("specialisations", e.target.value)} /></div>}
          <div className="field"><label htmlFor="gde">Notes</label><textarea id="gde" value={f.description} maxLength={4000} style={{ minHeight: 60 }} onChange={(e) => set("description", e.target.value)} /></div></div></details>
        {err && <p className="err" role="alert">{err}</p>}
        <div className="row"><button type="button" className="btn primary lg" disabled={busy || !f.title.trim()} onClick={save}>{goal ? "Save" : "Set this goal"}</button><button type="button" className="btn ghost" onClick={onCancel}>Cancel</button></div>
      </div>
    </Win>
  );
}
