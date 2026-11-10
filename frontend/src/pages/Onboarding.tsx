import { useState } from "react";
import { api, issues } from "../api/client";
import type { AttrKey, Me, Priority } from "../api/types";
import { ATTR_ORDER } from "../api/types";
import { Glyph, acStyle } from "../components/ui";

const FOCUSES: { attribute: AttrKey; label: string; detail: string; skill: string; value: string }[] = [
  { attribute: "money", label: "Money", detail: "Save, spend on purpose, get stable", skill: "financial_discipline", value: "Security" },
  { attribute: "career", label: "Career", detail: "Build skill and professional momentum", skill: "knowledge", value: "Growth" },
  { attribute: "relationships", label: "Relationships", detail: "Show up for your people", skill: "family", value: "Family" },
  { attribute: "workout", label: "Workout", detail: "Train and move", skill: "strength", value: "Strength" },
  { attribute: "health", label: "Health", detail: "Sleep, eat and recover well", skill: "recovery", value: "Health" },
];

const priorityFor = (selected: AttrKey[]): Record<AttrKey, Priority> => Object.fromEntries(
  ATTR_ORDER.map((attribute) => [attribute, selected.includes(attribute) ? "focus" : "dormant"]),
) as Record<AttrKey, Priority>;

export default function Onboarding({ me, onDone }: { me: Me; onDone: () => Promise<void> }) {
  const [selected, setSelected] = useState<AttrKey[]>(["workout", "money"]);
  const [outcome, setOutcome] = useState("");
  const [minutes, setMinutes] = useState(30);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const toggle = (attribute: AttrKey) => {
    setError(null);
    if (selected.includes(attribute)) return setSelected(selected.filter((key) => key !== attribute));
    if (selected.length < 2) setSelected([...selected, attribute]);
    else setError("Start with two areas. You can add the rest later.");
  };

  const submit = async () => {
    if (!selected.length) return;
    setBusy(true);
    setError(null);
    try {
      const text = outcome.trim();
      const suggestion = text.length >= 5
        ? await api<{ proposal: { title: string; attribute: AttrKey; skill_key: string; milestones: string[] } }>("/ai/goal-proposal", { method: "POST", body: { text } })
        : null;
      const choices = FOCUSES.filter((focus) => selected.includes(focus.attribute));
      const names = choices.map((focus) => focus.label.toLowerCase()).join(" and ");
      await api("/onboarding/complete", {
        method: "POST",
        body: {
          display_name: me.display_name,
          timezone: me.timezone,
          north_star: {
            statement: text || `Build a steadier life with ${names}.`,
            values: choices.map((focus) => focus.value),
            aspiration: null,
          },
          priorities: priorityFor(selected),
          capacity: {
            weekday_minutes: minutes,
            weekend_minutes: Math.min(900, minutes + 15),
            wake_time: "07:00",
            sleep_time: "23:30",
            preferred_window: "evening",
          },
          protected_blocks: [],
          development_areas: choices.map(({ attribute, skill }) => ({ attribute, skill_key: skill, claimed_state: null })),
          goals: suggestion ? [{
            title: suggestion.proposal.title,
            attribute: suggestion.proposal.attribute,
            skill_key: suggestion.proposal.skill_key,
            priority: "high",
            target_date: null,
            serves_value: choices.find((focus) => focus.attribute === suggestion.proposal.attribute)?.value ?? null,
            milestones: suggestion.proposal.milestones,
            specialisations: [],
          }] : [],
        },
      });
      await onDone();
    } catch (e) {
      setError(issues(e));
      setBusy(false);
    }
  };

  return (
    <div className="center">
      <div className="card narrow">
        <section className="win">
          <div className="winhead"><span className="gem" /><h2>Awakening</h2><span className="aside">1 minute</span></div>
          <div className="winbody stack" style={{ padding: 26 }}>
            <div className="mono small" style={{ color: "var(--accent)" }}>[System] Welcome, {me.display_name}.</div>
            <h1 className="h1">Pick what matters now.</h1>
            <p className="lede" style={{ margin: 0 }}>We’ll make the first plan. You can change every setting later—no life audit required.</p>
            <div className="stack" style={{ gap: 8 }}>
              <span className="label">Choose up to two areas</span>
              {FOCUSES.map((focus) => (
                <button key={focus.attribute} type="button" className="prow" aria-pressed={selected.includes(focus.attribute)}
                  style={{ ...acStyle(focus.attribute), width: "100%", textAlign: "left", cursor: "pointer" }} onClick={() => toggle(focus.attribute)}>
                  <span className="row" style={{ flexWrap: "nowrap" }}><Glyph k={focus.attribute} size={20} /><span><b>{focus.label}</b><span className="tiny dim" style={{ display: "block" }}>{focus.detail}</span></span></span>
                  <span className="tag">{selected.includes(focus.attribute) ? "Starting" : "Choose"}</span>
                </button>
              ))}
            </div>
            <div className="field"><label htmlFor="outcome">What would make the next month better? <span className="dim">Optional</span></label>
              <input id="outcome" value={outcome} maxLength={1000} onChange={(e) => setOutcome(e.target.value)} placeholder="e.g. Feel strong enough to run 5K without stopping" />
              <span className="tiny dim">If you write a goal, the System uses Strata to turn it into a starting path.</span></div>
            <div className="field"><span className="label">Time for a first plan</span>
              <div className="row">{[15, 30, 60].map((value) => <button key={value} type="button" className="chip" aria-pressed={minutes === value} onClick={() => setMinutes(value)}>{value} min/day</button>)}</div></div>
            {error && <p className="err" role="alert">{error}</p>}
            <button className="btn primary lg" type="button" disabled={!selected.length || busy} onClick={submit}>{busy ? "Building your plan…" : "Start my plan"}</button>
            <p className="tiny faint" style={{ margin: 0 }}>Your first plan uses small, real-world actions—not a backlog.</p>
          </div>
        </section>
      </div>
    </div>
  );
}
