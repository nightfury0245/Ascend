/* Moving from five lanes to six: what changed, then each move the Player can say yes or no to (UPG-01 to UPG-04). */
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, issues } from "../api/client";
import { useRefreshAll } from "../api/hooks";
import type { AttrKey, LanesUpgrade as Upgrade } from "../api/types";
import { ATTR, Glyph, Pips, STATES, Win, acStyle, useToast } from "../components/ui";

const GREW: [string[], AttrKey][] = [[["Career"], "work"], [["Workout", "Health"], "body"], [["New"], "mind"], [["New"], "learning"]];

export default function LanesUpgrade({ u }: { u: Upgrade }) {
  const refresh = useRefreshAll();
  const toast = useToast();
  const nav = useNavigate();
  const [explained, setExplained] = useState(!u.show_explainer);
  const [total] = useState(u.offers.length);
  const [busy, setBusy] = useState(false);
  const run = async (fn: () => Promise<unknown>) => { setBusy(true); try { await fn(); await refresh(); } catch (e) { toast(issues(e), true); } finally { setBusy(false); } };
  const seen = () => run(async () => { if (!total) nav("/lanes"); await api("/lanes/upgrade/seen", { method: "POST" }); setExplained(true); });
  const answer = (id: string, yes: boolean) => run(async () => { if (u.offers.length === 1) nav("/lanes"); await api(`/lanes/suggestions/${id}/${yes ? "accept" : "dismiss"}`, { method: "POST" }); });
  const o = u.offers[0], b = u.body_note;

  if (!explained || !o) return (
    <Page title="Your lanes grew">
      <div className="mono small" style={{ color: "var(--accent)" }}>[System] Everything you’ve earned came with you.</div>
      <h1 className="h1">Five lanes are now six</h1>
      <div>{GREW.map(([from, to]) => (
        <div key={to} className="grow" style={acStyle(to)}><span className="dim">{from.map((f) => <span key={f} style={{ display: "block" }}>{f}</span>)}</span><span className="ar" aria-label="is now">→</span>
          <span className="to"><Glyph k={to} size={22} />{ATTR[to].name}</span></div>))}</div>
      {b && <div className="banner stack" style={{ ...acStyle("body"), gap: 12 }}>
        <div className="lvjump" style={acStyle("body")}>
          <div className="lvl"><small>Workout</small><b>{b.old_levels.workout}</b></div><span aria-hidden="true">+</span>
          <div className="lvl"><small>Health</small><b>{b.old_levels.health}</b></div><span aria-hidden="true">→</span>
          <div className="lvl hot"><small>Body</small><b>{b.new_level}</b></div></div>
        <p className="small" style={{ margin: 0 }}>Workout and Health XP now count together, so Body’s level is higher than either was.</p></div>}
      <button type="button" className="btn primary lg wide" disabled={busy} onClick={seen}>{total ? "See what could move" : "See my lanes"}</button>
    </Page>
  );
  return (
    <Page title="Move this skill?" aside={total > 1 ? `${total - u.offers.length + 1} of ${total}` : undefined}>
      <h1 className="h2">{o.skill_name}</h1>
      <div className="row small" style={acStyle(o.from)}><Pips state={o.state} /><span>{STATES[o.state]}</span></div>
      <div className="grow" style={acStyle(o.to)}><span className="to" style={{ color: ATTR[o.from].color }}><Glyph k={o.from} size={22} />{ATTR[o.from].name}</span><span className="ar" aria-label="to">→</span>
        <span className="to"><Glyph k={o.to} size={22} />{ATTR[o.to].name}</span></div>
      <p style={{ margin: 0 }}>{o.reason}</p>
      <p className="small dim" style={{ margin: 0 }}>Its quests, goals and XP move with it. You can undo this for 30 days.</p>
      <button type="button" className="btn primary lg wide" disabled={busy} onClick={() => answer(o.id, true)}>Move it</button>
      <button type="button" className="btn wide" disabled={busy} onClick={() => answer(o.id, false)}>Keep it where it is</button>
    </Page>
  );
}

function Page({ title, aside, children }: { title: string; aside?: string; children: React.ReactNode }) {
  return <main className="center"><div className="card narrow"><Win title={title} aside={aside}><div className="winbody stack" style={{ padding: "22px 18px" }}>{children}</div></Win></div></main>;
}
