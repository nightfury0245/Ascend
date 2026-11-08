/* ===== Prototype state ===== */
const clone = o => JSON.parse(JSON.stringify(o));
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const NAV = [["status","Status"],["attributes","Attributes"],["quests","Quests"],["chronicle","Chronicle"],["player","Player"]];
const ROUTES = ["status","attributes","quests","chronicle","player"];
let S;
function freshState(scenario="day47", dir){
  const s = {
    dir: dir || (S && S.dir) || "a", scenario, route:"status", notes:(S && S.notes) || false, protoOpen:false,
    time:110, cap:110, energy:"medium", mode:"normal", qs:{}, revealed:false, dailyCleared:false, callAdded:false, snoozed:{},
    attrSel:"overview", skillSel:null, specSel:null, addingSkill:false, questTab:"daily", mqSel:"mq1", chronTab:"report",
    overlay:null, queue:[], run:null, db:null, skip:null, msg:null, justAdvanced:null, reflect:{energy:null},
    data:clone(ENG), purpose:clone(PURPOSE), cands:clone(CANDIDATES), rec:{step:0,reason:null}, rest:false,
    ob:{step:0,ns:"",values:[],asp:"",prio:{HLT:"Grow",WLT:"Grow",WIS:"Grow",CON:"Grow",CHR:"Grow",CTR:"Grow"},text:"",months:"6",tpl:null,criteria:[],areas:{},baseline:{},wk:90,we:180,slots:{"Gym 19:30":1,"Dinner 21:00":1,"Weekend mornings":0},mode:"new"}
  };
  if(scenario==="lowenergy"){ s.time=45; s.energy="low"; }
  if(scenario==="recovery"){ s.route="recovery"; s.data.player.day=51; s.data.player.continuity="48 of 51 days active"; }
  if(scenario==="new"){ s.route="onboarding"; }
  return s;
}
S = freshState();
{ const h=location.hash.replace("#",""); if(ROUTES.includes(h)) S.route=h; }

/* ===== Lookups ===== */
const attr = id => S.data.attrs.find(a=>a.id===id);
const attrName = id => (attr(id)||{}).name||id;
function findSkill(id){ for(const a of S.data.attrs) for(const s of a.skills){ if(s.id===id) return {a,s}; for(const sp of (s.specs||[])) if(sp.id===id) return {a,s,sp}; } return null; }
const neglected = () => S.data.attrs.filter(a=>NEGLECT_DAYS[a.priority] && a.lastEv>NEGLECT_DAYS[a.priority] && !S.snoozed[a.id]);
const GLYPHS={HLT:'<path d="M3 12h4l2-5 4 10 2-5h6"/>',WLT:'<path d="M4 18l5-5 4 3 7-8"/><path d="M15 8h5v5"/>',WIS:'<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',CON:'<circle cx="9" cy="12" r="5"/><circle cx="15" cy="12" r="5"/>',CHR:'<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',CTR:'<path d="M12 3v5M12 16v5M3 12h5M16 12h5M6 6l3 3M15 15l3 3M18 6l-3 3M9 15l-3 3"/>'};
const glyph = (id,sz=18) => `<svg class="ag" width="${sz}" height="${sz}" viewBox="0 0 24 24" fill="none" stroke="var(--ac)" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${GLYPHS[id]||GLYPHS.WIS}</svg>`;
const ac = id => `--ac:${(attr(id)||{}).color||"var(--accent)"}`;
const pips = (state,claim) => `<span class="pips" aria-label="${STATES[state]}">${STATES.slice(1).map((_,i)=>`<i class="${i<state?(claim?"claim":"on"):""}"></i>`).join("")}</span>`;
const kindTag = k => ({core:'<span class="tag core">Core</span>',side:'<span class="tag side">Bonus</span>',challenge:'<span class="tag chal">Challenge</span>',explore:'<span class="tag expl">Exploration</span>',min:'<span class="tag core">Minimum clear</span>'}[k]||"");
const prioTag = p => `<span class="tag prio p-${p.toLowerCase()}">${p}</span>`;
const attrTag = (id,path) => `<span class="tag at" style="${ac(id)}">${glyph(id,12)} ${esc(attrName(id))}${path?` › ${esc(path)}`:""}</span>`;
function icon(n){
  const p={status:'<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><circle cx="12" cy="10" r="2.6"/><path d="M7.5 16.2c1.2-2 2.7-3 4.5-3s3.3 1 4.5 3"/>',
  attributes:'<path d="M12 3l7.8 4.5v9L12 21l-7.8-4.5v-9z"/><path d="M12 8l3.5 2v4L12 16l-3.5-2v-4z"/>',
  quests:'<path d="M6 3h9l3 3v15H6z"/><path d="M9 9h6M9 13h6M9 17h3"/>',
  chronicle:'<path d="M4 19h16"/><path d="M6 15l4-4 3 3 5-6"/><circle cx="18" cy="8" r="1.4"/>',
  player:'<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>'}[n];
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">${p}</svg>`;
}
const sigil = `<svg viewBox="0 0 40 40" width="38" height="38" aria-label="System"><path d="M20 2l18 18-18 18L2 20z" fill="none" stroke="var(--accent)" stroke-width="1.5"/><path d="M20 9l11 11-11 11L9 20z" fill="none" stroke="var(--accent)" stroke-opacity=".5"/><circle cx="20" cy="20" r="3" fill="var(--accent)"/></svg>`;
function qGlyph(q,st){
  if(st==="cleared"||st==="partial") return `<span class="glyph done-g"><svg width="14" height="14" viewBox="0 0 14 14"><path d="M2 7l3 3 7-7" stroke="currentColor" stroke-width="2" fill="none"/></svg></span>`;
  if(q.kind==="explore" && !S.revealed) return `<span class="glyph"><span class="mono small">?</span></span>`;
  return `<span class="glyph" style="${ac(q.attr)}">${glyph(q.attr,16)}</span>`;
}

/* ===== Radar: six axes, clockwise Health → Contribution, axes clickable ===== */
function radar(opts={}){
  const A=ORDER.map(attr); const n=6, cx=150, cy=138, R=opts.big?104:92, max=60;
  const pt=(i,r)=>{const a=-Math.PI/2+i*2*Math.PI/n; return [cx+r*Math.cos(a), cy+r*Math.sin(a)];};
  let rings=""; [.25,.5,.75,1].forEach(f=>{rings+=`<polygon points="${A.map((_,i)=>pt(i,R*f).join(",")).join(" ")}" fill="none" stroke="var(--line)"/>`;});
  const axes=A.map((a,i)=>`<line x1="${cx}" y1="${cy}" x2="${pt(i,R)[0]}" y2="${pt(i,R)[1]}" stroke="var(--line)"/>`).join("");
  const poly=A.map((a,i)=>pt(i,R*Math.min(a.score,max)/max).join(",")).join(" ");
  const dots=A.map((a,i)=>{const [x,y]=pt(i,R*Math.min(a.score,max)/max); return `<circle cx="${x}" cy="${y}" r="3.5" style="--ac:${a.color};fill:var(--ac)"/>`;}).join("");
  const labels=A.map((a,i)=>{const [x,y]=pt(i,R+24); const sel=S.route==="attributes"&&S.attrSel===a.id;
    return `<g class="rlabel${sel?" sel":""}" style="--ac:${a.color}" data-a="openAttr" data-v="${a.id}" role="button" tabindex="0" aria-label="Open ${a.name}"><rect x="${x-44}" y="${y-13}" width="88" height="26" rx="4" fill="transparent"/><text x="${x}" y="${y-1}" text-anchor="middle" style="fill:var(--ac)" font-size="11.5" font-weight="600">${a.name}</text><text x="${x}" y="${y+11}" text-anchor="middle" fill="var(--dim)" font-size="10">${a.score}${a.priority==="Focus"?" · Focus":a.priority==="Dormant"?" · Dormant":""}</text></g>`;}).join("");
  return `<svg class="radar${opts.big?" big":""}" viewBox="0 0 300 280" role="img" aria-label="Complete human radar: ${A.map(a=>a.name+" "+a.score).join(", ")}">${rings}${axes}<polygon points="${poly}" fill="var(--accent)" fill-opacity=".12" stroke="var(--accent)" stroke-width="1.5" ${opts.unv?'stroke-dasharray="4 3"':''}/>${dots}${labels}</svg>`;
}

/* ===== Planning engine (deterministic, explainable) ===== */
function plan(){
  const notes=[]; const T=S.time, low=S.energy==="low", high=S.energy==="high";
  if(S.rest) return {mode:"rest",core:[],opt:[],notes:["Rest day logged. Continuity is intact and nothing carries over."]};
  const byId=id=>({...S.cands.find(c=>c.id===id)});
  if(S.mode==="recovery"){
    const g=byId("q-graph"); g.min=g.minLow; g.sub=g.subLow; g.scoped=true;
    const r=byId("q-run"); r.kind="side"; r.min=r.minLow; r.sub=r.subLow; r.scoped=true;
    return {mode:"recovery",core:[g],opt:[r],notes:["Recovery protocol, day 1 of 3: one core quest at reduced scope, no bonus focus quests.","Your run stays as an optional easy run in the gym hour.","Difficulty is held. It won't rise until you've cleared 3 days in a row."]};
  }
  if(T<30) return {mode:"minimum",core:[],opt:[],min:MIN_CLEAR,notes:["Under 30 minutes: a Minimum Clear keeps continuity. Pick any one."]};
  let core=S.cands.filter(c=>c.kind==="core").map(c=>({...c})).sort((a,b)=>b.score-a.score);
  if(low){ core.forEach(c=>{ if(c.minLow){ c.min=c.minLow; c.sub=c.subLow; c.scoped=true; } }); notes.push("Energy low: every core quest trimmed to its essential version. Difficulty held."); }
  const focus=()=>core.filter(c=>!c.slot); let used=focus().reduce((a,c)=>a+c.min,0);
  while(used>T && focus().length>1){ const r=focus().pop(); core=core.filter(c=>c.id!==r.id); used-=r.min; notes.push(`${r.title} moved to tomorrow: it doesn't fit in ${T} minutes.`); }
  const f0=focus()[0]; if(f0 && used>T && !f0.scoped && f0.minLow){ f0.min=f0.minLow; f0.sub=f0.subLow; f0.scoped=true; used=f0.min; notes.push(`${f0.title} trimmed to fit ${T} minutes.`); }
  const opt=[]; let free=T-used;
  const side=S.cands.find(c=>c.kind==="side" && !c.slot && !c.offerOnly);
  if(side){ if(low) notes.push("Bonus quests removed for today. They never count against you."); else if(free>=side.min){ opt.push({...side}); free-=side.min; notes.push(`Bonus quest added in the ${free+side.min} minutes left.`); } }
  S.cands.filter(c=>c.kind==="side"&&c.slot&&!c.offerOnly).forEach(c=>opt.push({...c}));
  const call=S.cands.find(c=>c.id==="q-call"); if(call && S.callAdded) opt.push({...call});
  const chal=S.cands.find(c=>c.kind==="challenge");
  if(chal && !low){ const unlocked=S.qs["q-graph"]?.status==="cleared"; if(high && T>=150){ opt.push({...chal}); if(!unlocked) notes.push("High energy and extra time go to a harder problem, not more problems."); } else opt.push({...chal,locked:!unlocked}); }
  if(!notes.length || (S.energy==="medium" && T===S.cap)) notes.unshift(`${T-free} of ${T} focus minutes planned.${core.some(c=>c.slot)?" Your run sits in the gym hour, outside this budget.":""}`);
  return {mode:low?"low":"normal",core,opt,notes,used:T-free};
}

/* ===== Shell ===== */
function shell(inner){
  const nav=NAV.map(([id,l])=>`<button class="navbtn" data-a="nav" data-v="${id}" ${S.route===id?'aria-current="page"':''}>${icon(id)}<span>${l}</span></button>`).join("");
  return `<div class="shell"><nav class="rail" aria-label="Main"><div class="sigil">${sigil}</div>${nav}</nav><main class="main" id="main">${inner}</main></div><nav class="tabbar" aria-label="Main">${nav}</nav>`;
}
function topbar(){
  const p=S.data.player; const pct=Math.max(0,Math.min(100,(p.xp-p.xpBase)/(p.xpNext-p.xpBase)*100));
  return `<div class="mstrip"><span class="lvl-s">LV <b>${p.level}</b></span><span class="rank">${p.rank}</span><div style="flex:1"><div class="xpbar"><i style="width:${pct}%"></i></div><div class="small dim num">${p.xp} / ${p.xpNext} XP</div></div></div>
  <div class="topbar"><span class="daystamp">DAY ${p.day} · ${S.scenario==="recovery"?"THU 12 NOV":"SUN 8 NOV"}</span><span class="sysmsg" id="sysmsg" aria-live="polite"></span></div>`;
}
function northStar(){
  return `<button class="northstar" data-a="nav" data-v="player" aria-label="Your North Star"><svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.8L2 12l7.8-2.2z" fill="var(--accent)"/></svg><span class="ns-l">North Star</span><span class="ns-t">${esc(S.purpose.statement)}</span><span class="ns-v">${S.purpose.values.map(v=>`<span>${esc(v)}</span>`).join("")}</span></button>`;
}
function sysText(){
  if(S.msg) return S.msg;
  if(S.route==="recovery") return S.rec.step?"Plan recalibrated. Nothing was lost.":"Player returned after 3 days. Recalibrating.";
  if(S.rest) return "Rest day logged. Quests resume tomorrow at reduced volume.";
  if(S.mode==="recovery") return "Recovery protocol active. One quest today.";
  if(S.scenario==="day1") return "Calibration day. Today measures your real starting point.";
  if(S.energy==="low") return "Low energy logged. Today's quests were trimmed, not cancelled.";
  return "Daily quests issued across 2 attributes. One unlock is within reach.";
}

/* ===== Status ===== */
function questRow(q){
  const st=S.qs[q.id]?.status; const cls=["q"]; if(st==="cleared"||st==="partial") cls.push("done"); if(q.locked) cls.push("locked");
  const sealed=q.kind==="explore" && !S.revealed; if(sealed) cls.push("sealed"); if(q.kind==="explore" && S.revealed && S.justRevealed) cls.push("reveal");
  if(sealed) return `<button class="${cls.join(" ")}" data-a="sealed">${qGlyph(q)}<div><div class="t">SEALED</div><div class="s">Opens when today's core quests are cleared.</div><div class="meta">${kindTag("explore")}<span class="tag">${q.min} min</span></div></div><div class="r"><b>?</b>reward</div></button>`;
  const stLabel = st==="cleared"?'<span class="tag good">Cleared</span>':st==="partial"?'<span class="tag good">Partly cleared</span>':st==="skipped"?'<span class="tag">Moved to tomorrow</span>':"";
  return `<button class="${cls.join(" ")}" style="${ac(q.attr)}" ${q.locked?'aria-disabled="true" data-a="lockedq"':`data-a="open" data-v="${q.id}"`}>${qGlyph(q,st)}<div><div class="t">${esc(q.title)}</div><div class="s">${q.locked?"Unlocks when Graph Gate is cleared":esc(q.sub)}</div><div class="meta">${kindTag(q.kind)}${attrTag(q.attr,q.path)}${q.slot?`<span class="tag slot">${esc(q.slot)}</span>`:""}${q.scoped?'<span class="tag">Trimmed</span>':""}${stLabel}</div></div><div class="r"><b class="num">${q.min} min</b>${st==="cleared"&&S.qs[q.id].xp?`+${S.qs[q.id].xp} XP`:`+${q.xp} XP`}</div></button>`;
}
function todayWindow(compact){
  const P=plan(); const exp=S.cands.find(c=>c.kind==="explore");
  const coreDone=P.core.length && P.core.every(q=>["cleared","partial"].includes(S.qs[q.id]?.status));
  let body="";
  if(P.mode==="rest") body=`<div class="winbody"><div class="banner rec">Rest is part of the plan. Nothing was lost and nothing carries over. Tomorrow starts at 45 minutes.</div><div class="row" style="margin-top:12px"><button class="btn" data-a="unrest">I have time after all</button></div></div>`;
  else if(P.mode==="minimum") body=`<div class="groupl">Minimum clear · pick one</div><div class="qlist">${P.min.map(m=>`<button class="q ${S.qs[m.id]?.status==="cleared"?"done":""}" style="${ac(m.attr)}" data-a="minclear" data-v="${m.id}">${qGlyph(m,S.qs[m.id]?.status)}<div><div class="t">${esc(m.title)}</div><div class="s">${esc(m.sub)}</div><div class="meta">${kindTag("min")}${attrTag(m.attr)}</div></div><div class="r"><b>${m.min} min</b>+20 XP</div></button>`).join("")}</div>`;
  else {
    const T=S.mode==="recovery"?45:S.time; const all=[...P.core,...P.opt].filter(q=>!q.locked&&!q.slot);
    const seg=all.map(q=>{const st=S.qs[q.id]?.status; return `<i class="${["cleared","partial"].includes(st)?"done":q.kind==="core"?"c":"b"}" style="width:${q.min/T*100}%" title="${esc(q.title)}"></i>`}).join("");
    const attrsToday=[...new Set(P.core.map(q=>q.attr))];
    body=`<div class="groupl">Core · required for the daily clear · ${attrsToday.map(a=>attrName(a)).join(" + ")}</div><div class="qlist">${P.core.map(questRow).join("")}</div>
     ${P.opt.length?`<div class="groupl">Optional · never counts against you</div><div class="qlist">${P.opt.map(questRow).join("")}</div>`:""}
     ${(P.mode==="normal"||P.mode==="low")&&exp?`<div class="qlist">${questRow(exp)}</div>`:""}
     ${compact?"":`<div class="winbody" style="border-top:1px solid var(--line)"><div class="budget" aria-label="Focus time budget">${seg}</div><div class="legend"><span style="--c:var(--accent)">Core</span><span style="--c:var(--accent2)">Optional</span><span style="--c:var(--good)">Cleared</span><span style="--c:transparent">${P.used??P.core.filter(c=>!c.slot).reduce((a,c)=>a+c.min,0)} of ${T} focus min · life quests use protected time</span></div></div>`}`;
  }
  const cond=(S.mode==="recovery"||S.rest||compact)?"":`<div class="winbody" style="border-bottom:1px solid var(--line)"><div class="row" style="gap:14px"><span class="small dim">Focus time</span><div class="seg" role="group" aria-label="Focus time today">${[...new Set([20,45,S.cap,150])].sort((a,b)=>a-b).map(t=>`<button data-a="time" data-v="${t}" aria-pressed="${S.time===t}">${t}m</button>`).join("")}</div><span class="small dim">Energy</span><div class="seg" role="group" aria-label="Energy">${["low","medium","high"].map(e=>`<button data-a="energy" data-v="${e}" aria-pressed="${S.energy===e}">${e[0].toUpperCase()+e.slice(1)}</button>`).join("")}</div></div><ul class="notes">${P.notes.map(n=>`<li>${esc(n)}</li>`).join("")}</ul></div>`;
  const recNotes=(S.mode==="recovery"&&!compact)?`<div class="winbody" style="border-bottom:1px solid var(--line)"><ul class="notes" style="margin:0">${P.notes.map(n=>`<li>${esc(n)}</li>`).join("")}</ul></div>`:"";
  const head=S.mode==="recovery"?"Recovery quest":P.mode==="minimum"?"Minimum clear":"Daily quest";
  return `<section class="win"><div class="winhead"><span class="gem"></span><h2>${head}</h2><span class="aside">${coreDone?"Cleared":P.mode==="minimum"?"Any one clears the day":P.mode==="rest"?"Rest day":"Clear: "+P.core.length+" core"}</span></div>${cond}${recNotes}${body}</section>`;
}
function neglectWindow(){
  const N=neglected(); if(!N.length || S.scenario==="day1") return "";
  return N.map(a=>`<section class="win notice" style="${ac(a.id)}"><div class="winhead"><span class="gem"></span><h2>System notice</h2><span class="aside">${a.name} · ${a.priority}</span></div><div class="winbody stack" style="gap:10px"><div class="row" style="gap:10px;flex-wrap:nowrap">${glyph(a.id,22)}<div><b>${a.name} has been quiet for ${a.lastEv} days.</b> <span class="dim">You set it to ${a.priority}, so the System checks in after ${NEGLECT_DAYS[a.priority]} days. ${a.id==="CON"?"Family is one of your North Star values.":""}</span></div></div>
   ${a.id==="CON"?`<div class="small">Suggestion: <b>Call Home</b>, 10 minutes after dinner tonight. Optional, and it doesn't touch your focus time.</div>`:""}
   <div class="row"><button class="btn primary" data-a="acceptNudge" data-v="${a.id}">${a.id==="CON"?"Add it to today":"Suggest a side quest"}</button><button class="btn ghost" data-a="snooze" data-v="${a.id}">Not this week</button><button class="btn ghost" data-a="setDormant" data-v="${a.id}">Set ${a.name} to Dormant</button></div></div></section>`).join("");
}
function playerWindow(){
  const p=S.data.player; const pct=Math.max(0,Math.min(100,(p.xp-p.xpBase)/(p.xpNext-p.xpBase)*100)); const unv=S.scenario==="day1";
  return `<section class="win player"><div class="winhead"><span class="gem"></span><h2>Status</h2><span class="aside">${esc(p.continuity)}</span></div><div class="winbody stack">
   <div class="ident"><div class="lvl"><small>LV</small><b class="num">${p.level}</b></div><div style="flex:1;min-width:0"><div class="row" style="gap:8px"><span class="h2" style="font-size:22px">${esc(p.name)}</span><span class="rank" title="Rank is earned through trials, not XP">${p.rank}</span></div><div class="small dim" title="${esc(p.titleWhy)}">${esc(p.title)}</div>
   <div class="xpbar" aria-label="Experience"><i style="width:${pct}%"></i></div><div class="small dim num" style="display:flex;justify-content:space-between;margin-top:3px"><span>${p.xp} XP</span><span>Level ${p.level+1} at ${p.xpNext}</span></div></div></div>
   ${radar({unv})}
   <div class="alist">${ORDER.map(id=>{const a=attr(id); const ng=neglected().includes(a); return `<button class="arow" style="${ac(id)}" data-a="openAttr" data-v="${id}">${glyph(id,16)}<span class="anb"><span class="an">${a.name}</span><span class="ap">${a.priority}${ng?` · <span style="color:var(--warn)">quiet ${a.lastEv} days</span>`:""}</span></span><span class="spacer"></span><span class="as num">${a.score}</span><span class="al mono small dim">Lv ${a.lv}</span></button>`;}).join("")}</div>
   <p class="small faint" style="margin:0">${unv?"Dashed outline: self-rated and not yet verified. Calibration quests replace these with measured states.":"Each axis shows evidence-backed development. Tap any attribute to open its skill tree and history."}</p>
  </div></section>`;
}
function unlockWindow(){
  if(S.scenario==="day1") return `<section class="win unlock"><div class="winhead"><span class="gem"></span><h2>Next unlock</h2></div><div class="winbody"><div class="h2" style="font-size:18px">Your measured map</div><p class="small dim" style="margin:6px 0 0">Clear both calibration quests and the System replaces your self-ratings with measured states. Your first Rank Trial appears after that.</p></div></section>`;
  const g=findSkill("graphs").sp; const t=S.data.trials[0];
  if(t.state==="open") return `<section class="win unlock"><div class="winhead"><span class="gem"></span><h2>Unsealed</h2></div><div class="winbody"><div class="row" style="gap:8px;${ac("WLT")}">${glyph("WLT")}<div class="h2" style="font-size:18px">${t.name}</div></div><p class="small dim" style="margin:6px 0 10px">${esc(t.desc)}</p><div class="row"><button class="btn primary" data-a="trial" data-v="t-graph">View trial</button></div></div></section>`;
  const n=g.next; return `<section class="win unlock"><div class="winhead"><span class="gem"></span><h2>Next unlock</h2><span class="aside">${n.have}/${n.need}</span></div><div class="winbody"><div class="row" style="gap:8px;${ac("WLT")}">${glyph("WLT")}<div class="h2" style="font-size:18px">${t.name}</div></div><div class="prog">${Array.from({length:n.need},(_,i)=>`<i class="${i<n.have?"on":""}"></i>`).join("")}</div><p class="small dim" style="margin:0">Graphs needs ${n.need-n.have} more independent medium solve to reach Capable. <b style="color:var(--ink)">Graph Gate</b> today gives you two chances.</p></div></section>`;
}
function changedWindow(){
  const items=S.data.log.slice(0,2);
  return `<section class="win"><div class="winhead"><span class="gem"></span><h2>What changed</h2><span class="aside">System log</span></div><div class="winbody"><div class="log">${items.map(logItem).join("")}</div><button class="btn ghost small" style="padding-left:0" data-a="nav" data-v="chronicle" data-t="log">See every adjustment</button></div></section>`;
}
const logItem = l => `<div class="logi" style="${ac(l.attr)}"><div class="mono small faint">${l.d}<div style="margin-top:6px">${glyph(l.attr,16)}</div></div><div><div class="what">${esc(l.what)}</div><div class="chg">${esc(l.chg)}</div><ul>${l.why.map(w=>`<li>${esc(w)}</li>`).join("")}</ul>${l.exp?`<div class="small" style="margin-top:6px;color:var(--good)">Expected: ${esc(l.exp)}</div>`:""}</div></div>`;
function vStatus(){
  const rb=S.scenario==="lowenergy"&&S.energy==="low"?`<div class="banner" style="margin-bottom:16px">You checked in with low energy and 45 minutes. Core quests were trimmed instead of cancelled, so the chain holds without the strain.</div>`:"";
  const recb=S.mode==="recovery"?`<div class="banner rec" style="margin-bottom:16px">Welcome back. No backlog was created while you were away. Today asks for 30 minutes.</div>`:"";
  const clr=S.dailyCleared?`<div class="banner rec" style="margin-bottom:16px">Daily quest cleared. Everything else today is optional.</div>`:"";
  return shell(`${topbar()}${northStar()}${rb}${recb}${clr}<div class="grid-status"><div class="stack" style="gap:20px">${neglectWindow()}${todayWindow()}${S.scenario==="day1"?"":changedWindow()}</div><div class="stack side" style="gap:20px">${playerWindow()}${unlockWindow()}</div></div>`);
}

/* ===== Attributes ===== */
function vAttributes(){
  const tabs=`<div class="tabs atabs" role="tablist" style="margin:18px 0"><button role="tab" aria-selected="${S.attrSel==="overview"}" data-a="openAttr" data-v="overview">Overview</button>${ORDER.map(id=>{const a=attr(id); return `<button role="tab" style="${ac(id)}" aria-selected="${S.attrSel===id}" data-a="openAttr" data-v="${id}">${glyph(id,14)} ${a.name}<b>${a.score}</b></button>`;}).join("")}</div>`;
  const head=`<h1 class="h1">Attributes</h1><p class="lede">Six dimensions of a complete human. Your priorities decide where quests go; nothing forces them to grow at the same pace.</p>`;
  return shell(`${topbar()}${head}${tabs}${S.attrSel==="overview"?attrOverview():attrDetail(attr(S.attrSel))}`);
}
function attrOverview(){
  const cards=ORDER.map(id=>{const a=attr(id); const ng=neglected().includes(a); const pct=(a.xp-a.xpBase)/(a.xpNext-a.xpBase)*100;
    return `<button class="win acard" style="${ac(id)}" data-a="openAttr" data-v="${id}"><div class="winbody stack" style="gap:8px"><div class="row" style="gap:10px;flex-wrap:nowrap">${glyph(id,26)}<div style="flex:1;min-width:0"><div class="aname">${a.name}</div><div class="small dim">${esc(a.epithet)}</div></div><div class="ascore num">${a.score}</div></div>
     <div class="row" style="gap:6px">${prioTag(a.priority)}${ng?`<span class="tag warn">Quiet ${a.lastEv} days</span>`:""}<span class="tag">${a.trend}</span></div>
     <div class="xpbar ax"><i style="width:${pct}%"></i></div><div class="small dim num" style="display:flex;justify-content:space-between"><span>Lv ${a.lv}</span><span>${a.evWeek} evidence this week</span></div></div></button>`;}).join("");
  return `<div class="grid-ov"><section class="win"><div class="winhead"><span class="gem"></span><h2>Complete human</h2><span class="aside">Tap an axis</span></div><div class="winbody">${radar({big:true})}<p class="small dim" style="margin:6px 0 0">The shape is yours. Wealth leads because you set it to Focus for your job switch. Contribution is Dormant by choice, so it's not counted as neglect.</p></div></section><div class="acards">${cards}</div></div>`;
}
function attrDetail(a){
  if(!a) return "";
  const pct=(a.xp-a.xpBase)/(a.xpNext-a.xpBase)*100; const ng=neglected().includes(a);
  if(!a.skills.find(s=>s.id===S.skillSel)) S.skillSel=(a.skills.find(s=>s.specs)||a.skills.find(s=>!s.undiscovered&&!s.private)||a.skills[0]).id;
  const sk=a.skills.find(s=>s.id===S.skillSel);
  const header=`<section class="win ahead" style="${ac(a.id)}"><div class="winbody"><div class="row" style="gap:18px;align-items:center">
    <div class="abig">${glyph(a.id,40)}</div><div style="flex:1;min-width:220px"><h2 class="h1" style="font-size:clamp(28px,3.4vw,40px)">${a.name}</h2><p class="lede" style="margin:2px 0 0">${esc(a.epithet)}</p></div>
    <div class="astat"><div class="k">Development</div><div class="v num">${a.score}</div><div class="small dim">${a.trend}</div></div>
    <div class="astat" style="min-width:160px"><div class="k">Level ${a.lv}</div><div class="xpbar ax"><i style="width:${pct}%"></i></div><div class="small dim num">${a.xp} / ${a.xpNext} XP</div></div></div>
    <hr class="sep"><div class="row" style="gap:12px"><span class="small dim">Priority</span><div class="seg" role="group" aria-label="${a.name} priority">${PRIORITIES.map(p=>`<button data-a="setPrio" data-v="${a.id}|${p}" aria-pressed="${a.priority===p}">${p}</button>`).join("")}</div><span class="small dim">${PRIORITY_HINT[a.priority]}</span></div>
    ${ng?`<div class="banner" style="margin-top:12px">Quiet for ${a.lastEv} days. <button class="btn ghost small" data-a="acceptNudge" data-v="${a.id}">Add a short quest</button></div>`:""}
    ${a.priority==="Dormant"?`<div class="banner" style="margin-top:12px">Dormant by your choice. No quests and no nudges. Everything you've built here is kept.</div>`:""}
    ${a.pattern?`<div class="banner" style="margin-top:12px">Character grows from <b>how</b> you play, not from what a quest contains. Its evidence comes from patterns over weeks (consistency, coming back after breaks, honest debriefs), so nothing is counted twice.</div>`:""}
  </div></section>`;
  // constellation
  const n=a.skills.length; const pos=a.skills.map((s,i)=>{const ang=-Math.PI/2+i*2*Math.PI/n; return [50+34*Math.cos(ang),50+37*Math.sin(ang)];});
  const lines=a.skills.map((s,i)=>`<line x1="50" y1="50" x2="${pos[i][0]}" y2="${pos[i][1]}" class="${s.state>=3?"lit":""}" vector-effect="non-scaling-stroke"/>`).join("");
  const nodes=a.skills.map((s,i)=>{const cls=["node","cnode"]; if(s.undiscovered) cls.push("undis"); if(s.private) cls.push("priv"); if(s.unverified) cls.push("unv"); if((s.specs||[]).some(x=>x.near)) cls.push("near"); if((s.specs||[]).some(x=>x.weak)) cls.push("weak"); if(S.justAdvanced===s.id) cls.push("adv");
    return `<button class="${cls.join(" ")}" style="left:${pos[i][0]}%;top:${pos[i][1]}%" data-a="skill" data-v="${s.id}" aria-pressed="${s.id===S.skillSel}"><div class="nm">${esc(s.name)}</div><div class="sm">${s.private?"Private":s.undiscovered?"Undiscovered":STATES[s.state]}${s.unverified?" · self-rated":""}${s.specs?` · ${s.specs.length} specialisations`:""}${s.pattern?" · pattern":""}</div>${s.private||s.undiscovered?"":`<div style="margin-top:6px">${pips(s.state,s.unverified)}</div>`}</button>`;}).join("");
  const constel=`<section class="win" style="${ac(a.id)}"><div class="winhead"><span class="gem"></span><h2>${a.name} skill tree</h2><span class="aside">${a.skills.filter(s=>!s.undiscovered).length} of ${n} active</span></div><div class="treewrap"><div class="tree constel"><svg class="links" viewBox="0 0 100 100" preserveAspectRatio="none">${lines}</svg><div class="ccore">${glyph(a.id,30)}<div class="num">${a.score}</div></div>${nodes}</div></div>
   <div class="winbody" style="border-top:1px solid var(--line)">${S.addingSkill?`<div class="row"><label class="sr" for="newSkill">New skill name</label><input id="newSkill" type="text" placeholder="e.g. Public speaking" style="max-width:280px"><button class="btn primary" data-a="addSkill">Add skill</button><button class="btn ghost" data-a="toggleAdd">Cancel</button></div>`:`<div class="row"><button class="btn small" data-a="toggleAdd">Add a skill</button><span class="small dim">Undiscovered skills stay quiet until you awaken them.</span></div>`}</div></section>`;
  // detail
  const spec=sk.specs&&(sk.specs.find(x=>x.id===S.specSel)||sk.specs.find(x=>x.near)||sk.specs[0]);
  const focusNode=spec||sk;
  const ladder=STATES.map((st,i)=>{const c=i<focusNode.state?"past":i===focusNode.state?"cur":(focusNode.next&&i===focusNode.next.to)?"next":""; return `<div class="st ${c}"><span class="dot"></span><span>${st}<span class="faint small"> · ${STATE_HINT[i]}</span></span><span class="mono small">${i===focusNode.state?"now":(focusNode.next&&i===focusNode.next.to)?"next":""}</span></div>`;}).reverse().join("");
  let detail;
  if(sk.private) detail=`<div class="winbody stack"><div class="banner">Private skill. Only you see it. It's excluded from AI processing, weekly reports and the radar unless you turn that on.</div><div class="row"><button class="btn">Open private notes</button></div></div>`;
  else if(sk.undiscovered) detail=`<div class="winbody stack"><p class="dim" style="margin:0">Undiscovered. The System won't issue quests for ${esc(sk.name)} until you awaken it.</p><div class="row"><button class="btn primary" data-a="awaken" data-v="${sk.id}">Awaken ${esc(sk.name)}</button></div></div>`;
  else detail=`<div class="winbody stack">
    <div class="row">${sk.pattern?'<span class="tag">Pattern evidence</span>':""}${sk.sensitive?'<span class="tag">Self-reported · never diagnosed</span>':""}${sk.unverified?'<span class="tag">Self-rated, unverified</span>':'<span class="tag good">Verified by evidence</span>'}</div>
    ${sk.ev?`<div class="small">${esc(sk.ev)}</div>`:""}${sk.rule?`<div class="small dim">Next state when: ${esc(sk.rule)}</div>`:""}
    ${sk.specs?`<div><div class="small dim" style="margin-bottom:6px">Specialisations · evidence is credited to exactly one</div><div class="specs">${sk.specs.map(x=>`<button class="spec ${x.id===spec.id?"on":""}" data-a="spec" data-v="${x.id}"><span>${esc(x.name)}${x.weak?' <span class="tag warn">Weak spot</span>':""}${x.near?' <span class="tag core">Near</span>':""}</span>${pips(x.state)}</button>`).join("")}<button class="spec add" data-a="toast" data-v="Specialisations can be added, renamed or archived here.">Add a specialisation</button></div></div>`:""}
    ${spec?`<div class="h2" style="font-size:18px">${esc(spec.name)} <span class="small dim">· ${STATES[spec.state]}</span></div>`:""}
    ${focusNode.next?`<div class="banner"><div class="small dim">To reach ${STATES[focusNode.next.to]}</div><div style="font-weight:600;margin:2px 0 8px">${esc(focusNode.next.rule)}</div><div class="unlock"><div class="prog" style="margin:0">${Array.from({length:focusNode.next.need},(_,i)=>`<i class="${i<focusNode.next.have?"on":""}"></i>`).join("")}</div></div><div class="small dim" style="margin-top:6px">${focusNode.next.have} of ${focusNode.next.need}</div></div>`:""}
    ${focusNode.summary?`<div class="small">${esc(focusNode.summary)}</div>`:""}
    <div class="ladder">${ladder}</div>
    ${focusNode.evidence?`<div><div class="small dim" style="margin-bottom:4px">Evidence ledger</div>${focusNode.evidence.map(e=>`<div class="ev"><span class="when">${e[0]}</span><span>${esc(e[1])} <span class="faint">${esc(e[2])}</span></span><span class="tag ${["Independent","Reviewed","Best"].includes(e[3])?"good":""}">${esc(e[3]||"")} ${esc(e[4]||"")}</span></div>`).join("")}</div>`:""}
   </div>`;
  const detailWin=`<section class="win" style="${ac(a.id)}"><div class="winhead"><span class="gem"></span><h2>${esc(sk.name)}</h2><span class="aside">${a.name}</span></div>${detail}</section>`;
  // quests + history
  const mqs=S.data.mainQuests.filter(m=>m.attr===a.id); const today=[...plan().core,...plan().opt].filter(q=>q.attr===a.id);
  const qwin=`<section class="win" style="${ac(a.id)}"><div class="winhead"><span class="gem"></span><h2>${a.name} quests</h2></div><div class="winbody stack" style="gap:10px">
    <div class="small dim">Main quests</div>${mqs.length?mqs.map(m=>`<button class="mqline" data-a="openMq" data-v="${m.id}"><span class="tag ${m.status==="Active"?"core":""}">${m.status}</span> ${esc(m.title)}</button>`).join(""):`<p class="small dim" style="margin:0">${a.pattern?"No main quest. Character is built through how you approach every other quest.":"No main quest. Side quests only."}</p>${a.pattern?"":`<div><button class="btn small" data-a="newmq">Declare a ${a.name} main quest</button></div>`}`}
    <div class="small dim" style="margin-top:6px">Today</div>${today.length?`<div class="qlist" style="margin:0 -16px">${today.map(questRow).join("")}</div>`:`<p class="small dim" style="margin:0">${a.priority==="Dormant"?"Dormant: no quests issued.":"Nothing today for this attribute."}</p>`}
   </div></section>`;
  const h=a.hist; const w=420,hh=130,pl=26,pb=20; const X=i=>pl+i*(w-pl-12)/(h.length-1), Y=v=>hh-pb-(v/60)*(hh-pb-8);
  const hwin=`<section class="win" style="${ac(a.id)}"><div class="winhead"><span class="gem"></span><h2>History</h2><span class="aside">7 weeks</span></div><div class="winbody"><svg class="chart" viewBox="0 0 ${w} ${hh}" role="img" aria-label="${a.name} development over 7 weeks: ${h[0]} to ${h[h.length-1]}">${[0,30,60].map(v=>`<line class="grid" x1="${pl}" x2="${w-12}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${pl-6}" y="${Y(v)+4}" text-anchor="end">${v}</text>`).join("")}<polyline fill="none" stroke="var(--ac)" stroke-width="2" points="${h.map((v,i)=>`${X(i)},${Y(v)}`).join(" ")}"/><circle cx="${X(h.length-1)}" cy="${Y(h[h.length-1])}" r="4" fill="var(--ac)"/>${h.map((_,i)=>`<text x="${X(i)}" y="${hh-4}" text-anchor="middle">W${i+1}</text>`).join("")}</svg>
    <div class="log" style="margin-top:6px">${S.data.log.filter(l=>l.attr===a.id).slice(0,2).map(logItem).join("")||'<p class="small faint">No System adjustments for this attribute yet.</p>'}</div></div></section>`;
  return `${header}<div class="grid-sk" style="display:grid;gap:20px;margin-top:20px;align-items:start">${constel}${detailWin}</div><div class="grid-2" style="margin-top:20px;align-items:start">${qwin}${hwin}</div>`;
}

/* ===== Quests ===== */
function vQuests(){
  const tabs=[["daily","Today"],["main","Main quests"],["trials","Trials & rank"]]; let inner="";
  if(S.questTab==="daily"){
    const tm=[{kind:"core",title:"Graph Gate II",sub:findSkill("graphs").sp.state>=4?"Two hard-leaning mediums: Graphs is now Capable":"Retry two unseen medium graph problems",attr:"WLT",path:"Earning Power › Graphs",min:60,xp:150},{kind:"core",title:"Design: Notification system",sub:"Moved to the start of your evening block",attr:"WLT",path:"Earning Power › System Design",min:45,xp:120},{kind:"core",title:"Strength session",sub:"In your gym hour",attr:"HLT",path:"Strength",min:45,xp:50,slot:"Gym · 19:30"},{kind:"side",title:"Decision review",sub:"Revisit one decision from your journal now that you know the outcome",attr:"WIS",path:"Decision-making",min:10,xp:30}];
    inner=`<div class="grid-2" style="align-items:start">${todayWindow(true)}<section class="win"><div class="winhead"><span class="gem"></span><h2>Tomorrow · draft</h2><span class="aside">Final at 06:00</span></div><div class="qlist">${tm.map(q=>`<div class="q" style="cursor:default;${ac(q.attr)}">${qGlyph(q)}<div><div class="t">${q.title}</div><div class="s">${q.sub}</div><div class="meta">${kindTag(q.kind)}${attrTag(q.attr,q.path)}${q.slot?`<span class="tag slot">${q.slot}</span>`:""}</div></div><div class="r"><b>${q.min} min</b>+${q.xp} XP</div></div>`).join("")}</div><div class="winbody small dim" style="border-top:1px solid var(--line)">Drafted from today's results across your attributes. Your morning check-in sets the final plan.</div></section></div>`;
  } else if(S.questTab==="main"){
    const m=S.data.mainQuests.find(q=>q.id===S.mqSel)||S.data.mainQuests[0];
    const groups=ORDER.map(id=>{const a=attr(id); const list=S.data.mainQuests.filter(q=>q.attr===id);
      return `<div class="mqgroup" style="${ac(id)}"><div class="row" style="gap:8px;margin-bottom:6px">${glyph(id,16)}<b>${a.name}</b>${prioTag(a.priority)}</div>${list.length?list.map(q=>`<button class="win mq ${q.status==="Dormant"?"dormant":""}" data-a="mq" data-v="${q.id}" style="${q.id===m.id?"border-color:var(--ac)":""}"><div class="winbody" style="padding:12px 14px"><div class="row" style="gap:6px;margin-bottom:4px"><span class="tag ${q.status==="Active"?"core":""}">${q.status}</span></div><div style="font-weight:600">${esc(q.title)}</div><div class="small dim" style="margin-top:3px">${q.daysLeft?`Target ${q.target} · ${q.daysLeft} days`:q.status==="Dormant"?"No quests issued while dormant":esc(q.target)}</div></div></button>`).join(""):`<p class="small faint" style="margin:0 0 4px">${id==="CHR"?"Built through how you play, not a main quest.":"Side quests only."}</p>`}</div>`;}).join("");
    inner=`<div class="grid-status grid-mq"><div class="stack">${groups}<button class="btn" data-a="newmq">Declare a new main quest</button></div>
     <section class="win" style="${ac(m.attr)}"><div class="winhead"><span class="gem"></span><h2>Main quest</h2><span class="aside">${m.status}</span></div><div class="winbody stack">
      <div class="row">${attrTag(m.attr,m.skill)}${(m.also||[]).map(x=>`<span class="tag">also builds ${attrName(x)}</span>`).join("")}</div>
      <h1 class="h1" style="font-size:clamp(24px,2.6vw,32px)">${esc(m.title)}</h1><p class="lede" style="margin:0">${esc(m.why)}</p>
      ${m.forecast?`<div class="banner"><b>${esc(m.forecast)}</b><div class="small dim" style="margin-top:4px">${esc(m.forecastWhy||"")}</div></div>${m.id==="mq1"?trajectoryChart():""}`:`<div class="banner">Parked by you on Sep 23. Waking it adds its quests to the planner and reduces time for active quests.</div><div><button class="btn">Wake this quest</button></div>`}
      ${m.chapters.length?`<div class="chapters">${m.chapters.map(c=>`<div class="ch ${c.state==="done"?"done":c.state==="cur"?"cur":""}"><div class="mk">${c.n}</div><div><div style="font-weight:600">${c.name} <span class="small dim">· ${c.state==="done"?"cleared":c.state==="cur"?"current chapter":"ahead"}</span></div><ul class="cond">${c.cond.map(x=>`<li class="${x[1]?"ok":""}">${esc(x[0])}</li>`).join("")}</ul></div></div>`).join("")}</div>`:""}
     </div></section></div>`;
  } else {
    const rp=S.data.rankPath;
    inner=`<div class="grid-2" style="align-items:start"><section class="win"><div class="winhead"><span class="gem"></span><h2>Rank ${S.data.player.rank} → ${rp.to}</h2></div><div class="winbody stack"><p class="small dim" style="margin:0">Overall rank rises only through trials in more than one attribute, plus one signal from outside the System. XP and level never raise rank.</p><ul style="list-style:none;padding:0;margin:0;display:flex;flex-direction:column;gap:10px">${rp.req.map(r=>`<li class="row" style="justify-content:space-between;flex-wrap:nowrap;gap:12px"><span><span class="tag ${r[1]?"good":""}">${r[1]?"Met":"Open"}</span> ${esc(r[0])}</span><span class="mono small dim">${esc(r[2])}</span></li>`).join("")}</ul><div class="row small dim">History: <span class="rank" style="font-size:14px">E</span> Sep 23 <span class="rank" style="font-size:14px">D</span> Oct 19 (Trial of Arrays, Trial of Discipline)</div></div></section>
     <div class="stack">${S.data.trials.map(t=>`<button class="win mq" data-a="trial" data-v="${t.id}" style="${ac(t.attr)};${t.state==="locked"?"opacity:.6":""}"><div class="winbody"><div class="row" style="gap:6px;margin-bottom:6px"><span class="tag ${t.state==="open"?"chal":""}">${t.state==="open"?"Unsealed":t.state==="sealed"?"Sealed":"Locked"}</span>${attrTag(t.attr)}</div><div style="font-weight:600;font-size:16px">${t.name}</div><div class="small dim" style="margin-top:4px">${esc(t.state==="open"?t.desc:t.req)}</div></div></button>`).join("")}</div></div>`;
  }
  return shell(`${topbar()}<h1 class="h1">Quests</h1><p class="lede">Main quests belong to an attribute. Daily quests are today's steps. Trials prove you've arrived.</p><div class="tabs" role="tablist" style="margin:18px 0">${tabs.map(([id,l])=>`<button role="tab" aria-selected="${S.questTab===id}" data-a="qtab" data-v="${id}">${l}</button>`).join("")}</div>${inner}`);
}
function trajectoryChart(){
  const W=560,H=170,pl=34,pb=24; const act=[2,4,6,9,12,15,19,23]; const total=60, xN=27;
  const X=w=>pl+(w/xN)*(W-pl-10), Y=v=>H-pb-(v/total)*(H-pb-10);
  const line=act.map((v,i)=>`${X(i)},${Y(v)}`).join(" ");
  return `<figure style="margin:0"><svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Clear conditions met versus what the main quest needs"><defs><linearGradient id="agrad" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--accent)" stop-opacity=".25"/><stop offset="1" stop-color="var(--accent)" stop-opacity="0"/></linearGradient></defs>
   ${[0,20,40,60].map(v=>`<line class="grid" x1="${pl}" x2="${W-10}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${pl-6}" y="${Y(v)+4}" text-anchor="end">${v}</text>`).join("")}
   <polygon class="ar" points="${X(0)},${Y(0)} ${line} ${X(7)},${Y(0)}"/><polyline class="ln" points="${line}"/><polyline class="ln2" points="${X(7)},${Y(23)} ${X(24.5)},${Y(60)}"/>
   <line x1="${X(xN)}" x2="${X(xN)}" y1="10" y2="${H-pb}" stroke="var(--gold)" stroke-dasharray="2 3"/><text x="${X(xN)-6}" y="${H-pb-6}" text-anchor="end">Target 31 Mar</text>
   <circle class="pt" cx="${X(7)}" cy="${Y(23)}" r="4"/><text x="${X(7)+8}" y="${Y(23)+14}">Today · 23</text>${[0,8,16,24].map(w=>`<text x="${X(w)}" y="${H-6}" text-anchor="middle">wk ${w}</text>`).join("")}</svg>
   <figcaption class="small faint">Clear conditions met across all chapters (60 needed). Dashed: projection at your 4-week pace.</figcaption></figure>`;
}

/* ===== Chronicle ===== */
function vChronicle(){
  const W=S.data.week; const tabs=[["report","Weekly report"],["log","System log"],["prog","Progression"]]; let inner="";
  const grad=`<defs><linearGradient id="agrad" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--accent)" stop-opacity=".25"/><stop offset="1" stop-color="var(--accent)" stop-opacity="0"/></linearGradient></defs>`;
  if(S.chronTab==="report"){
    const maxEv=Math.max(...S.data.attrs.map(a=>a.evWeek),1);
    inner=`<div class="grid-2" style="align-items:start"><div class="stack" style="gap:20px"><section class="win"><div class="winhead"><span class="gem"></span><h2>${W.label}</h2><span class="aside">Report ready</span></div><div class="winbody stack">
      <div class="statgrid">${[["Core quests cleared",W.core],["Bonus quests cleared",W.bonus],["Evidence recorded",W.evidence],["Attributes with evidence","4 of 6"]].map(x=>`<div class="stat"><div class="k">${x[0]}</div><div class="v num">${x[1]}</div></div>`).join("")}</div>
      <div><div class="small dim">Advanced this week</div>${W.advanced.map(a=>{const id=S.data.attrs.find(x=>x.name===a[0]).id; return `<div class="row" style="justify-content:space-between;padding:6px 0;border-top:1px solid var(--line);${ac(id)}"><span class="row" style="gap:8px">${glyph(id,14)}<b>${a[1]}</b></span><span class="mono small" style="color:var(--accent)">${a[2]}</span></div>`;}).join("")}</div>
      <div class="stack" style="gap:8px"><div><span class="tag good">Easier</span> ${esc(W.easier)}</div><div><span class="tag chal">Still hard</span> ${esc(W.harder)}</div><div><span class="tag">Avoided</span> ${esc(W.avoided)}</div></div>
      <div class="banner"><div class="small dim">Pattern the System found</div><div style="margin-top:4px">${esc(W.pattern)}</div></div></div></section>
      <section class="win"><div class="winhead"><span class="gem"></span><h2>By attribute</h2><span class="aside">evidence this week</span></div><div class="winbody stack" style="gap:8px">${ORDER.map(id=>{const a=attr(id); return `<div class="barrow" style="${ac(id)}">${glyph(id,14)}<span class="bn">${a.name}</span><span class="bt"><i style="width:${a.evWeek/maxEv*100}%"></i></span><span class="num small">${a.evWeek}</span>${prioTag(a.priority)}</div>`;}).join("")}<p class="small dim" style="margin:4px 0 0">${esc(W.balance)}</p></div></section></div>
     <div class="stack" style="gap:20px">${solveChart(grad)}<section class="win"><div class="winhead"><span class="gem"></span><h2>Next week the System will</h2></div><div class="winbody"><ul class="notes" style="margin:0">${W.next.map(n=>`<li>${esc(n)}</li>`).join("")}</ul></div></section>
      <section class="win"><div class="winhead"><span class="gem"></span><h2>Your reflection</h2><span class="aside">2 minutes · optional</span></div><div class="winbody stack">
       <div class="field"><label for="rf1">Which attribute felt most alive this week?</label><input id="rf1" type="text" placeholder="One line is enough"></div>
       <div class="field"><label for="rf2">Did this week move you toward your North Star?</label><input id="rf2" type="text" placeholder="${esc(S.purpose.statement)}"></div>
       <div class="field"><label>Energy across the week</label><div class="seg" role="group" aria-label="Energy across the week">${[1,2,3,4,5].map(n=>`<button data-a="refE" data-v="${n}" aria-pressed="${S.reflect.energy===n}">${n}</button>`).join("")}</div></div>
       <div><button class="btn primary" data-a="saveReflect">Save reflection</button></div></div></section></div></div>`;
  } else if(S.chronTab==="log"){
    inner=`<section class="win" style="max-width:860px"><div class="winhead"><span class="gem"></span><h2>System log</h2><span class="aside">${S.data.log.length} adjustments</span></div><div class="winbody"><p class="small dim" style="margin:0 0 6px">Every change the System makes to your plan, with the evidence behind it. You can undo or override any entry.</p><div class="log">${S.data.log.map(logItem).join("")}</div></div></section>`;
  } else {
    const lh=S.data.levelHistory; const w=520,h=140,pl=28,pb=22; const X=i=>pl+i*(w-pl-14)/(lh.length-1), Y=v=>h-pb-(v/24)*(h-pb-8);
    inner=`<div class="grid-2" style="align-items:start"><section class="win"><div class="winhead"><span class="gem"></span><h2>Three kinds of progress</h2></div><div class="winbody stack"><p style="margin:0"><b>Level</b> rises with XP from every attribute. XP rewards effort: difficulty, independence and consistency.</p><p style="margin:0"><b>Development</b> (the radar) rises only when skills advance on evidence. Each piece of evidence counts toward one skill, once.</p><p style="margin:0"><b>Rank</b> rises only when you clear trials. It's the System's claim about what you can actually do.</p>
     <svg class="chart" viewBox="0 0 ${w} ${h}" role="img" aria-label="Player level by week">${grad}${[0,12,24].map(v=>`<line class="grid" x1="${pl}" x2="${w-14}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${pl-6}" y="${Y(v)+4}" text-anchor="end">${v}</text>`).join("")}<polygon class="ar" points="${X(0)},${Y(0)} ${lh.map((v,i)=>`${X(i)},${Y(v)}`).join(" ")} ${X(lh.length-1)},${Y(0)}"/><polyline class="ln" points="${lh.map((v,i)=>`${X(i)},${Y(v)}`).join(" ")}"/><text x="${X(lh.length-1)-4}" y="${Y(lh[lh.length-1])-8}" text-anchor="end">Lv ${S.data.player.level}</text><text x="${pl}" y="${h-5}">Sep 23</text><text x="${w-14}" y="${h-5}" text-anchor="end">today</text></svg></div></section>
     <section class="win"><div class="winhead"><span class="gem"></span><h2>Titles earned</h2></div><div class="winbody">${[["Pattern Hunter","25 independent medium solves","WLT","Nov 2"],["Steady Hand","Production Debugging reached Capable","WLT","Nov 6"],["Unbroken","Came back within 2 days after 3 breaks","CHR","Nov 1"],["First Light","First week with every core quest cleared","CHR","Sep 29"]].map(t=>`<div class="ev" style="grid-template-columns:22px 1fr auto;${ac(t[2])}">${glyph(t[2],16)}<span><b>${t[0]}</b><br><span class="small dim">${t[1]}</span></span><span class="when">${t[3]}</span></div>`).join("")}<div class="ev" style="grid-template-columns:22px 1fr auto;opacity:.55;${ac("CON")}">${glyph("CON",16)}<span><b>Keeper of the Hearth</b><br><span class="small dim">8 weeks in a row with a call home</span></span><span class="when">locked</span></div></div></section></div>`;
  }
  return shell(`${topbar()}<h1 class="h1">Chronicle</h1><p class="lede">What you did, what you can now prove, and every change the System made along the way.</p><div class="tabs" role="tablist" style="margin:18px 0">${tabs.map(([id,l])=>`<button role="tab" aria-selected="${S.chronTab===id}" data-a="ctab" data-v="${id}">${l}</button>`).join("")}</div>${inner}`);
}
function solveChart(grad){
  const sr=S.data.week.solveRate; const w=520,h=150,pl=30,pb=22; const X=i=>pl+i*(w-pl-14)/(sr.length-1), Y=v=>h-pb-(v/100)*(h-pb-8);
  return `<section class="win" style="${ac("WLT")}"><div class="winhead"><span class="gem"></span><h2>Graph independent solve rate</h2><span class="aside">target 80%</span></div><div class="winbody"><svg class="chart" viewBox="0 0 ${w} ${h}" role="img" aria-label="Independent solve rate rose from 38% to 71% over seven weeks">${grad}${[0,50,100].map(v=>`<line class="grid" x1="${pl}" x2="${w-14}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${pl-6}" y="${Y(v)+4}" text-anchor="end">${v}</text>`).join("")}<line x1="${pl}" x2="${w-14}" y1="${Y(80)}" y2="${Y(80)}" class="ln2"/><text x="${w-14}" y="${Y(80)-5}" text-anchor="end">target 80%</text><polygon class="ar" points="${X(0)},${Y(0)} ${sr.map((v,i)=>`${X(i)},${Y(v)}`).join(" ")} ${X(sr.length-1)},${Y(0)}"/><polyline class="ln" points="${sr.map((v,i)=>`${X(i)},${Y(v)}`).join(" ")}"/><circle class="pt" cx="${X(sr.length-1)}" cy="${Y(sr[sr.length-1])}" r="4"/><text x="${X(sr.length-1)-6}" y="${Y(sr[sr.length-1])+16}" text-anchor="end">71%</text>${sr.map((_,i)=>`<text x="${X(i)}" y="${h-5}" text-anchor="middle">W${i+1}</text>`).join("")}</svg></div></section>`;
}

/* ===== Player ===== */
function vPlayer(){
  const focusCount=S.data.attrs.filter(a=>a.priority==="Focus").length;
  return shell(`${topbar()}<h1 class="h1">Player</h1><p class="lede">Your North Star, your priorities and the limits the System plans inside.</p>
  <div class="grid-2" style="margin-top:20px;align-items:start">
   <section class="win"><div class="winhead"><span class="gem"></span><h2>North Star</h2><span class="aside">Guides every attribute</span></div><div class="winbody stack"><div class="h2" style="font-size:22px">${esc(S.purpose.statement)}</div><div class="row">${S.purpose.values.map(v=>`<span class="chip" aria-pressed="true" style="cursor:default">${esc(v)}</span>`).join("")}</div><p class="small dim" style="margin:0">${esc(S.purpose.aspiration)}</p><p class="small faint" style="margin:0">Your North Star isn't scored. The planner uses your values to break ties and to suggest quests in quiet attributes, and every quest shows which value it serves.</p><div><button class="btn small" data-a="toast" data-v="In the full product this opens an editor. Changes re-weight tomorrow's plan.">Edit North Star</button></div></div></section>
   <section class="win"><div class="winhead"><span class="gem"></span><h2>Attribute priorities</h2><span class="aside">${focusCount} of 2 Focus</span></div><div class="winbody">${ORDER.map(id=>{const a=attr(id); return `<div class="baseline" style="${ac(id)}"><div class="row" style="gap:8px;flex-wrap:nowrap">${glyph(id,16)}<b>${a.name}</b></div><div class="seg" role="group" aria-label="${a.name} priority">${PRIORITIES.map(p=>`<button data-a="setPrio" data-v="${id}|${p}" aria-pressed="${a.priority===p}">${p}</button>`).join("")}</div></div>`;}).join("")}<p class="small dim" style="margin:10px 0 0">Unequal is fine. The System only raises a notice when a Grow or Maintain attribute goes quiet, and never for Dormant ones.</p></div></section>
   <section class="win"><div class="winhead"><span class="gem"></span><h2>Capacity and life slots</h2></div><div class="winbody stack">
    <div class="field"><label>Focus time on weekdays</label><div class="seg" role="group" aria-label="Weekday minutes">${[45,90,110,150].map(t=>`<button aria-pressed="${t===110}">${t} min</button>`).join("")}</div></div>
    <div>${PROTECTED.map(p=>`<div class="ev" style="grid-template-columns:1fr auto"><span><b>${p.label}</b> <span class="dim small">${p.time}</span>${p.note?`<br><span class="small" style="color:var(--good)">${p.note}</span>`:""}</span><span class="tag">Protected</span></div>`).join("")}</div>
    <p class="small dim" style="margin:0">Focus time is for deliberate practice. Life slots can host Health and Connection quests without eating into it.</p></div></section>
   <section class="win"><div class="winhead"><span class="gem"></span><h2>Privacy and notices</h2></div><div class="winbody stack small">
    <div class="row" style="justify-content:space-between"><span>Private skills: Intimacy</span><span class="tag">Excluded from AI and reports</span></div>
    <div class="row" style="justify-content:space-between"><span>Mental Well-being</span><span class="tag">Self-reported, never diagnosed</span></div>
    <div class="row" style="justify-content:space-between"><span>Morning quest notice at 07:30</span><span class="tag good">On</span></div>
    <div class="row" style="justify-content:space-between"><span>Weekly report on Sunday</span><span class="tag good">On</span></div>
    <p class="dim" style="margin:0">One notice a day at most. No streak warnings, ever.</p></div></section></div>`);
}

/* ===== Recovery ===== */
function vRecovery(){
  const reasons=[["work","Work crunch"],["low","Low energy or unwell"],["mom","Lost momentum"],["life","Life happened"],["break","I needed a break"]]; const R=S.rec;
  const changes={work:["Focus quests capped at 45 minutes for 3 days","Quests move to the start of your evening, before you're drained"],low:["Focus quests capped at 30 minutes for 3 days","Health quests switch to easy walks; no new difficulty anywhere"],mom:["Tomorrow opens with a quest you're already good at, to restart the engine","A fresh exploration quest is added for novelty"],life:["Focus quests capped at 45 minutes for 3 days","A short Connection quest is offered, in case life meant people"],break:["Focus quests capped at 45 minutes for 3 days","Nothing else changes. Breaks are allowed."]};
  let body;
  if(R.step===0) body=`<div class="winbody stack"><h1 class="h1">Welcome back, ${esc(S.data.player.name)}.</h1><p class="lede" style="margin:0">Your last quest was on Sunday 8 Nov. The System paused while you were away: <b style="color:var(--ink)">no backlog was created</b>, and the quests you missed were released instead of piling up.</p><div class="statgrid" style="grid-template-columns:repeat(3,1fr)"><div class="stat"><div class="k">Continuity</div><div class="v">48 of 51 days</div></div><div class="stat"><div class="k">Level</div><div class="v">21 · kept</div></div><div class="stat"><div class="k">Attributes</div><div class="v">No decay</div></div></div><hr class="sep"><div class="field"><label>What got in the way? This only shapes the next few days.</label><div class="row">${reasons.map(r=>`<button class="chip" data-a="recReason" data-v="${r[0]}" aria-pressed="${R.reason===r[0]}">${r[1]}</button>`).join("")}</div></div><div class="row"><button class="btn primary lg" data-a="recNext" ${R.reason?"":"disabled"}>Recalibrate my plan</button><button class="btn ghost" data-a="recNext" data-v="skip">Skip the question</button></div></div>`;
  else body=`<div class="winbody stack"><div class="mono small" style="color:var(--accent)">Recalibrated</div><h1 class="h1">A lighter path back in.</h1><ul class="notes">${(changes[R.reason]||changes.break).map(c=>`<li>${c}</li>`).join("")}<li>Bonus quests are off until you've cleared 3 days in a row.</li><li>Your Wealth main quest forecast moved from 12 Mar to 18 Mar. Still 13 days ahead of target.</li></ul><div class="banner" style="${ac("CHR")}"><span class="row" style="gap:8px;flex-wrap:nowrap">${glyph("CHR",16)}<span>Coming back is evidence too. When you clear today's quest, <b>Character › Resilience</b> records a return after a break.</span></span></div><div class="banner">Today's quest: <b>Graph Gate, 1 problem, 30 minutes</b>.</div><div class="row"><button class="btn primary lg" data-a="recGo">Accept and see today's quest</button><button class="btn" data-a="recRest">Take a rest day today</button></div></div>`;
  return shell(`${topbar()}<section class="win" style="max-width:780px"><div class="winhead"><span class="gem"></span><h2>System notice</h2><span class="aside">3 days without quests</span></div>${body}</section>`);
}

/* ===== Onboarding (Awakening) ===== */
function vOnboarding(){
  const O=S.ob; const add=O.mode==="add"; const N=add?2:8; const step=add?O.step-3:O.step;
  const steps=`<div class="steps" aria-hidden="true">${Array.from({length:N},(_,i)=>`<i class="${i<=step?"on":""}"></i>`).join("")}</div>`;
  const T=O.tpl?TEMPLATES[O.tpl]:null; let b="";
  if(O.step===0) b=`<div class="winbody stack" style="padding:32px"><div class="typeline" id="tl1"></div><h1 class="h1" style="font-size:clamp(34px,5vw,56px)">You are the Player.<br>This is your System.</h1><p class="lede">It develops you as a whole person across six attributes: Health, Wealth, Wisdom, Connection, Character and Contribution. First it needs to know where you're headed.</p><div class="row" style="margin-top:8px"><button class="btn primary lg" data-a="obNext">Begin</button><span class="small faint">About 6 minutes</span></div></div>`;
  if(O.step===1) b=`<div class="winbody stack" style="padding:28px"><h1 class="h1">What's your North Star?</h1><p class="lede" style="margin:0">The life you're building, in a sentence. It isn't scored. It steers every quest the System suggests.</p>
    <div class="field"><label for="obNs">Your North Star</label><textarea id="obNs" data-in="ns" placeholder="e.g. Build a life of craft, freedom and the people I love">${esc(O.ns)}</textarea></div>
    <div class="row"><button class="chip" data-a="obNsEx">Use an example</button></div>
    <div class="field"><label>Pick up to 3 values</label><div class="row">${VALUES.map(v=>`<button class="chip" data-a="obVal" data-v="${v}" aria-pressed="${O.values.includes(v)}">${v}</button>`).join("")}</div></div>
    <div class="field"><label for="obAsp">In five years… (optional)</label><input id="obAsp" type="text" data-in="asp" value="${esc(O.asp)}" placeholder="Where you'd like to be"></div>
    <div class="row"><button class="btn primary lg" data-a="obNext" id="obGo1" ${O.ns.trim().length>8&&O.values.length?"":"disabled"}>Continue</button><button class="btn ghost" data-a="obBack">Back</button></div></div>`;
  if(O.step===2) b=`<div class="winbody stack" style="padding:28px"><h1 class="h1">Where should the System focus?</h1><p class="lede" style="margin:0">Nobody grows everything at once. Choose up to two Focus attributes. Dormant ones get no quests and no nudges.</p>
    <div>${ORDER.map(id=>{const a=ENG.attrs.find(x=>x.id===id); return `<div class="baseline" style="--ac:${a.color}"><div class="row" style="gap:10px;flex-wrap:nowrap">${glyph(id,20)}<div><b>${a.name}</b><div class="small dim">${esc(a.epithet)}</div></div></div><div class="seg" role="group" aria-label="${a.name} priority">${PRIORITIES.map(p=>`<button data-a="obPrio" data-v="${id}|${p}" aria-pressed="${O.prio[id]===p}">${p}</button>`).join("")}</div></div>`;}).join("")}</div>
    <div class="row"><button class="btn primary lg" data-a="obNext">Continue</button><button class="btn ghost" data-a="obBack">Back</button></div></div>`;
  if(O.step===3){ const foc=ORDER.filter(id=>O.prio[id]==="Focus").map(id=>ENG.attrs.find(a=>a.id===id).name);
    b=`<div class="winbody stack" style="padding:28px"><h1 class="h1">${add?"Declare a new main quest":"Declare your first main quest"}</h1><p class="lede" style="margin:0">${foc.length&&!add?`You chose ${foc.join(" and ")} as Focus. A main quest there gives the System the most to work with. `:""}Describe the outcome in your own words.</p>
    <div class="field"><label for="obText">Main quest</label><textarea id="obText" data-in="text" placeholder="e.g. Land a ₹40L+ backend role by March">${esc(O.text)}</textarea></div>
    <div class="row">${["Become interview-ready for ₹40L+ backend roles by March","Run a half marathon under 2 hours","Call my parents every week and actually listen"].map(t=>`<button class="chip" data-a="obEx" data-v="${esc(t)}">${esc(t)}</button>`).join("")}</div>
    <div class="field" style="max-width:260px"><label for="obM">By when?</label><select id="obM" data-in="months">${[["3","3 months"],["6","6 months"],["9","9 months"],["12","12 months"]].map(m=>`<option value="${m[0]}" ${O.months===m[0]?"selected":""}>${m[1]}</option>`).join("")}</select></div>
    <div class="row"><button class="btn primary lg" data-a="obNext" ${O.text.trim().length>8?"":"disabled"} id="obGo">Interpret my quest</button><button class="btn ghost" data-a="obBack">Back</button></div></div>`; }
  if(O.step===4){
    if(!O.interpreted) b=`<div class="winbody stack" style="padding:28px"><div class="typeline" id="tl2"></div><div class="scan"></div><p class="small dim">Mapping your goal to attributes and skills, drafting chapters…</p></div>`;
    else { const a=ENG.attrs.find(x=>x.id===T.attr); const val=(O.values.length?O.values:S.purpose.values)[0];
      b=`<div class="winbody stack" style="padding:28px"><div class="small mono" style="color:var(--accent)">Proposed main quest · edit anything</div><h1 class="h1" style="font-size:clamp(24px,3vw,34px)">${esc(T.title)}</h1>
     <div class="row" style="--ac:${a.color}"><span class="tag at">${glyph(a.id,12)} ${a.name} › ${esc(T.skill)}</span><span class="tag">also builds ${esc(T.also)}</span><span class="tag">serves ${esc(val)}</span></div>
     <p class="lede" style="margin:0">Outcome: ${esc(T.outcome)}. Target: ${O.months} months from today.</p>
     <div><div class="small dim" style="margin-bottom:4px">Clear conditions</div>${O.criteria.map((c,i)=>`<div class="crit"><span class="tag core">${i+1}</span><span>${esc(c)}</span><button class="btn ghost small" data-a="obRmCrit" data-v="${i}" aria-label="Remove condition">Remove</button></div>`).join("")}</div>
     <div><div class="small dim" style="margin-bottom:6px">Specialisations under ${esc(T.skill)}</div><div class="row">${T.specs.map(s=>`<span class="tag">${esc(s)}</span>`).join("")}</div></div>
     <div><div class="small dim" style="margin-bottom:6px">Chapters</div><div class="row">${T.chapters.map((c,i)=>`<span class="tag">${["I","II","III","IV","V"][i]} · ${esc(c)}</span>`).join("")}</div></div>
     <div class="row"><button class="btn primary lg" data-a="obNext">${add?"Add to quest log":"Looks right"}</button><button class="btn ghost" data-a="obBack">Rewrite</button></div></div>`; }
  }
  if(O.step===5){ const act=ORDER.filter(id=>O.prio[id]!=="Dormant");
    b=`<div class="winbody stack" style="padding:28px"><h1 class="h1">Choose your development areas</h1><p class="lede" style="margin:0">Pick the skills you want to work on now. The rest stay undiscovered until you're ready. Then rate your starting point for your main quest; those ratings stay <b style="color:var(--ink)">unverified</b> until calibration measures them.</p>
    <div class="stack" style="gap:12px">${act.map(id=>{const a=ENG.attrs.find(x=>x.id===id); return `<div style="--ac:${a.color}"><div class="row" style="gap:8px;margin-bottom:6px">${glyph(id,16)}<b>${a.name}</b>${prioTag(O.prio[id])}</div><div class="row">${a.skills.map(s=>`<button class="chip" data-a="obArea" data-v="${id}|${s.name}" aria-pressed="${!!(O.areas[id]||[]).includes(s.name)}">${s.name}</button>`).join("")}</div></div>`;}).join("")}</div>
    <hr class="sep"><div class="small dim">Starting point for ${esc(T.skill)}</div><div>${T.specs.slice(0,4).map(sp=>`<div class="baseline"><b>${esc(sp)}</b><div class="seg" role="group" aria-label="${esc(sp)} starting level">${["New to it","Know the idea","With help","On my own"].map((l,i)=>`<button data-a="obBase" data-v="${esc(sp)}|${i}" aria-pressed="${O.baseline[sp]===i}">${l}</button>`).join("")}</div></div>`).join("")}</div>
    <div class="row"><button class="btn primary lg" data-a="obNext">Continue</button><button class="btn ghost" data-a="obBack">Back</button></div></div>`; }
  if(O.step===6) b=`<div class="winbody stack" style="padding:28px"><h1 class="h1">How much time can you give it?</h1><p class="lede" style="margin:0">Focus time is for deliberate practice. Life slots let Health and Connection quests live inside time you already protect.</p>
    <div class="field"><label>Focus time on weekdays</label><div class="choice">${[30,60,90,120].map(m=>`<button class="opt" data-a="obWk" data-v="${m}" aria-pressed="${O.wk===m}">${m} min<small>${m<=30?"Minimum mode":m<=60?"Steady":m<=90?"Committed":"Intense"}</small></button>`).join("")}</div></div>
    <div class="field"><label>Weekends</label><div class="choice">${[60,120,180,240].map(m=>`<button class="opt" data-a="obWe" data-v="${m}" aria-pressed="${O.we===m}">${m} min</button>`).join("")}</div></div>
    <div class="field"><label>Life slots the System may use for quests</label><div class="row">${Object.keys(O.slots).map(k=>`<button class="chip" data-a="obSlot" data-v="${esc(k)}" aria-pressed="${!!O.slots[k]}">${esc(k)}</button>`).join("")}</div></div>
    <p class="small dim" style="margin:0">Work and sleep are always protected. The System never plans above your capacity.</p>
    <div class="row"><button class="btn primary lg" data-a="obNext">Register me</button><button class="btn ghost" data-a="obBack">Back</button></div></div>`;
  if(O.step===7) b=`<div class="winbody stack" style="padding:32px;align-items:center;text-align:center"><div class="typeline" id="tl3"></div><div class="row" style="justify-content:center;gap:18px"><div class="lvl"><small>LV</small><b>1</b></div><span class="rank" style="font-size:34px;padding:2px 16px">E</span></div><h1 class="h1">Player registered.</h1><p class="small" style="margin:0"><span class="dim">North Star:</span> ${esc(O.ns||PURPOSE.statement)}</p><div class="row" style="justify-content:center">${ORDER.map(id=>{const a=ENG.attrs.find(x=>x.id===id); return `<span class="tag at" style="--ac:${a.color}">${glyph(id,12)} ${a.name} · ${O.prio[id]}</span>`;}).join("")}</div><p class="lede" style="margin:0 auto">Everyone starts at Rank E. Your first daily quest is ready: two calibration quests that replace your self-ratings with real measurements.</p><button class="btn primary lg" data-a="obFinish">Open today's quest</button></div>`;
  return `<div class="ob"><div class="card">${steps}<section class="win">${O.step>0&&O.step<7?`<div class="winhead"><span class="gem"></span><h2>${add?"New main quest":"Awakening"}</h2><span class="aside">${add?step+1:O.step} / ${add?2:6}</span></div>`:""}${b}</section></div></div>`;
}

/* ===== Overlays ===== */
function questById(id){ const P=plan(); return [...P.core,...P.opt].find(x=>x.id===id) || S.cands.find(c=>c.id===id); }
function ovBrief(id){
  const q=questById(id); const st=S.qs[id]?.status;
  const skipUI=S.skip===id?`<div class="field"><label>Why not today? The System uses this to plan better.</label><div class="row">${["No time","Too tired","Too hard right now","Not relevant","Something came up"].map(r=>`<button class="chip" data-a="skipWhy" data-v="${r}">${r}</button>`).join("")}</div></div>`:"";
  return `<div class="scrim" data-a="close"><div class="sheet win" role="dialog" aria-modal="true" aria-label="${esc(q.title)}" data-stop="1" style="${ac(q.attr)}"><div class="winhead"><span class="gem"></span><h3>Quest info</h3><span class="aside">${q.format}</span></div><div class="winbody stack">
   <div class="row">${kindTag(q.kind)}${attrTag(q.attr,q.path)}<span class="tag">${esc(q.diff)}</span>${q.slot?`<span class="tag slot">${esc(q.slot)}</span>`:""}${q.scoped?'<span class="tag">Trimmed for today</span>':""}</div>
   <h2 class="h1" style="font-size:clamp(26px,3vw,36px)">${esc(q.title)}</h2><p class="lede" style="margin:0">${esc(q.sub)}</p>
   <div class="banner"><div class="small dim">Why this quest, today</div><div style="margin-top:3px">${esc(q.why)}</div>${q.value?`<div class="small" style="margin-top:8px;color:var(--accent)">Serves your North Star value: ${esc(q.value)}</div>`:""}</div>
   <div><div class="small dim" style="margin-bottom:4px">Clear conditions</div><ul class="notes" style="margin:0">${q.clear.map(c=>`<li style="color:var(--ink)">${esc(c)}</li>`).join("")}</ul></div>
   ${q.problems?`<div class="small"><span class="dim">Problems:</span> ${q.problems.slice(0,q.scoped?1:2).map(esc).join(" · ")}</div>`:""}
   <div class="statgrid" style="grid-template-columns:repeat(3,1fr)"><div class="stat"><div class="k">Estimate</div><div class="v num">${q.min} min</div></div><div class="stat"><div class="k">XP to ${attrName(q.attr)}</div><div class="v num">${q.xp}</div></div><div class="stat"><div class="k">Evidence goes to</div><div class="v" style="font-size:14px;padding-top:4px">${esc((q.path||"").split(" › ").pop()||attrName(q.attr))} only</div></div></div>
   ${skipUI}
   <div class="row">${st==="cleared"?`<span class="tag good">Cleared</span><button class="btn" data-a="close">Close</button>`:`<button class="btn primary lg" data-a="start" data-v="${q.id}">Start quest</button>${q.kind==="core"&&S.skip!==id?`<button class="btn ghost" data-a="skip" data-v="${q.id}">Not today</button>`:""}<span class="spacer"></span><button class="btn ghost" data-a="close">Close</button>`}</div>
  </div></div></div>`;
}
function ovRun(){
  const R=S.run; const q=R.q;
  return `<div class="focus" role="dialog" aria-modal="true" aria-label="Quest in progress" style="${ac(q.attr)}"><div class="row" style="gap:8px;justify-content:center">${glyph(q.attr,18)}<span class="mono small" style="color:var(--accent);letter-spacing:.2em">QUEST IN PROGRESS</span></div><div class="h2">${esc(q.title)}</div><div class="timer" id="timer">00:00</div><div class="ring"><i id="ringf" style="width:0%"></i></div><div class="small dim">Estimate ${R.min} min</div>
   <ul class="notes" style="text-align:left;max-width:440px">${(q.clear||[]).map((c,i)=>`<li><label style="display:flex;gap:8px;align-items:baseline;cursor:pointer"><input type="checkbox" data-a="chk" data-v="${i}" ${R.chk[i]?"checked":""}> <span>${esc(c)}</span></label></li>`).join("")}</ul>
   ${R.stuck?`<div class="win" style="max-width:460px;text-align:left"><div class="winbody stack"><b>Stuck? Pick what helps.</b><div class="row"><button class="chip" data-a="stuckHint">Show a hint (counts as "used a hint")</button><button class="chip" data-a="stuckSmaller">Break it into a smaller step</button><button class="chip" data-a="stuckBlock">Report a blocker and stop</button></div>${R.hint?`<div class="banner small">Hint: if a cycle exists in a directed graph, a DFS will meet a node that's still on the current path. Track three states: unvisited, visiting, done.</div>`:""}${R.smaller?`<div class="banner small">Smaller step: draw the graph for example 2 and list each node's in-degree. Then decide where a topological order would start.</div>`:""}</div></div>`:""}
   <div class="row" style="justify-content:center"><button class="btn" data-a="pause">${R.paused?"Resume":"Pause"}</button><button class="btn" data-a="stuck">I'm stuck</button><button class="btn primary lg" data-a="finish">Complete quest</button></div>
   <button class="btn ghost small" data-a="ff">Prototype: skip ahead 50 minutes</button></div>`;
}
function ovDebrief(){
  const D=S.db; const q=D.q; const solving=q.attr==="WLT"&&q.kind!=="explore"&&q.kind!=="min"; const fail=D.outcome&&D.outcome!=="cleared";
  const ok=D.outcome&&(!solving||D.help||D.outcome==="no")&&D.feel&&(!fail||D.reason);
  return `<div class="scrim"><div class="sheet win" role="dialog" aria-modal="true" aria-label="Debrief" style="${ac(q.attr)}"><div class="winhead"><span class="gem"></span><h3>Debrief</h3><span class="aside">${esc(q.title)}</span></div><div class="winbody stack">
   <p class="small dim" style="margin:0">A few taps. This is how the System learns what to give you tomorrow.</p>
   <div class="field"><label>Did you clear it?</label><div class="choice">${[["cleared","Cleared","All conditions met"],["partial","Partly","Some of it"],["no","Not cleared","Ran out or got stuck"]].map(o=>`<button class="opt" data-a="dbSet" data-v="outcome|${o[0]}" aria-pressed="${D.outcome===o[0]}">${o[1]}<small>${o[2]}</small></button>`).join("")}</div></div>
   ${solving&&D.outcome!=="no"?`<div class="field"><label>How did you get there?</label><div class="choice">${[["none","On my own"],["hint","Used a hint"],["solution","Needed the solution"]].map(o=>`<button class="opt" data-a="dbSet" data-v="help|${o[0]}" aria-pressed="${D.help===o[0]}">${o[1]}</button>`).join("")}</div></div>`:""}
   <div class="field"><label>How did it feel?</label><div class="choice">${[["easy","Too easy"],["right","About right"],["hard","Too hard"]].map(o=>`<button class="opt" data-a="dbSet" data-v="feel|${o[0]}" aria-pressed="${D.feel===o[0]}">${o[1]}</button>`).join("")}</div></div>
   ${fail?`<div class="field"><label>What got in the way?</label><div class="row">${["Too difficult","Not enough time","Estimate was off","Low energy","Interrupted","Missing a prerequisite","Lost interest"].map(r=>`<button class="chip" data-a="dbSet" data-v="reason|${r}" aria-pressed="${D.reason===r}">${r}</button>`).join("")}</div></div>`:""}
   <div class="field"><label>Time spent</label><div class="row"><button class="btn small" data-a="dbTime" data-v="-5" aria-label="5 minutes less">−5</button><span class="mono num" style="min-width:70px;text-align:center">${D.minutes} min</span><button class="btn small" data-a="dbTime" data-v="5" aria-label="5 minutes more">+5</button><span class="small dim">estimate ${D.est} min</span></div></div>
   <div class="field"><label for="dbNote">Anything worth remembering? (optional)</label><input id="dbNote" type="text" placeholder="e.g. Forgot to handle disconnected components"></div>
   <div class="row"><button class="btn primary lg" data-a="dbSubmit" ${ok?"":"disabled"}>Record evidence</button><span class="small dim">${ok?"":"Answer the questions above to record"}</span></div>
  </div></div></div>`;
}
function ovReward(r){
  const p=S.data.player; const pct=Math.max(0,Math.min(100,(p.xp-p.xpBase)/(p.xpNext-p.xpBase)*100)); const a=attr(r.attr);
  return `<div class="scrim"><div class="sheet win reward" role="dialog" aria-modal="true" aria-label="Quest result" style="${ac(r.attr)}"><div class="winbody stack stagger" style="padding:28px">
   <div><div class="mono small" style="color:var(--accent);letter-spacing:.25em">${r.outcome==="cleared"?"QUEST CLEARED":r.outcome==="partial"?"QUEST PARTLY CLEARED":"QUEST RECORDED"}</div><div class="xp num" id="xpcount">+0</div><div class="row" style="justify-content:center;gap:6px">${glyph(r.attr,14)}<span class="small dim">experience to ${a.name} · Lv ${a.lv}</span></div></div>
   <div style="text-align:left">${r.lines.map(l=>`<div class="xpline"><span>${esc(l[0])}</span><b>${esc(l[1])}</b></div>`).join("")}<div class="xpbar" style="margin-top:12px"><i style="width:${pct}%"></i></div><div class="small dim num" style="display:flex;justify-content:space-between;margin-top:4px"><span>Player level ${p.level}</span><span>${p.xp} / ${p.xpNext}</span></div>${r.levelUp||r.attrUp?`<div class="banner" style="margin-top:10px;border-left-color:var(--gold)">${r.attrUp?`<b style="color:var(--ac)">${a.name} reached Lv ${a.lv}.</b> `:""}${r.levelUp?`<b style="color:var(--gold)">Player level ${p.level}.</b> `:""}<span class="dim small">Levels track effort. Rank is decided by trials.</span></div>`:""}</div>
   <div class="evcard"><div class="small" style="color:var(--good);font-weight:600;margin-bottom:6px">Evidence recorded</div>${r.evidence.map(e=>`<div class="small" style="padding:3px 0">${esc(e)}</div>`).join("")}<div class="small faint" style="margin-top:6px">Credited once, to ${esc(r.credit)}.</div></div>
   ${r.adapt.length?`<div style="text-align:left"><div class="small dim" style="margin-bottom:4px">What the System will change</div><ul class="notes" style="margin:0">${r.adapt.map(x=>`<li style="color:var(--ink)">${esc(x)}</li>`).join("")}</ul></div>`:""}
   <div><button class="btn primary lg" data-a="next">${r.after?"Continue":"Back to Status"}</button></div>
  </div></div></div>`;
}
function ovSkillAdv(o){
  return `<div class="cine" role="dialog" aria-modal="true" aria-label="Skill advanced" style="${ac(o.attr)}"><div class="rings"><i></i><i></i><i></i></div><div class="inner"><div class="kicker appear row" style="gap:8px;justify-content:center">${glyph(o.attr,16)} ${attrName(o.attr).toUpperCase()} · SKILL ADVANCED</div><div class="big appear d1">${esc(o.name)}</div><div class="transition appear d2"><span class="dim">${o.from}</span><svg width="40" height="12" viewBox="0 0 40 12"><path d="M0 6h36M30 1l6 5-6 5" stroke="var(--accent)" fill="none" stroke-width="1.5"/></svg><span class="to">${o.to}</span></div><p class="appear d3 dim" style="margin:0">${esc(o.proof)}</p><p class="appear d3 small" style="margin:0;color:var(--ac)">${attrName(o.attr)} development ${o.scoreFrom} → ${o.scoreTo}</p>${o.unlock?`<div class="appear d4 banner" style="border-left-color:var(--gold)"><b style="color:var(--gold)">Unsealed:</b> ${esc(o.unlock)}</div>`:""}<div class="appear d4 row" style="justify-content:center;margin-top:8px"><button class="btn primary lg" data-a="next">Continue</button><button class="btn" data-a="viewSkill" data-v="${o.id}">See the evidence</button></div></div></div>`;
}
function ovDailyClear(){
  const e=S.cands.find(c=>c.kind==="explore"); const P=plan(); const at=[...new Set(P.core.map(q=>attrName(q.attr)))];
  return `<div class="cine" role="dialog" aria-modal="true" aria-label="Daily quest cleared"><div class="rings"><i></i><i></i></div><div class="inner"><div class="kicker appear">DAILY QUEST CLEARED</div><div class="big appear d1" style="font-size:clamp(34px,6vw,56px)">Day ${S.data.player.day} complete.</div><p class="appear d2 dim" style="margin:0">You moved ${at.join(" and ")} forward today. Everything else is optional.</p><p class="appear d2 small" style="margin:0;${ac("CHR")};color:var(--ac)">Character › Discipline pattern updated: 45 of 48 days active. Recorded once per day, never per quest.</p>${e?`<div class="appear d3 win" style="text-align:left;width:100%;${ac(e.attr)}"><div class="winbody"><div class="small dim" style="margin-bottom:6px">A sealed quest has opened</div><div class="row" style="gap:6px;margin-bottom:6px">${kindTag("explore")}${attrTag(e.attr,e.path)}<span class="tag">${e.min} min</span></div><div style="font-weight:600;font-size:17px">${e.title}</div><div class="small dim">${e.sub}</div></div></div>`:""}<div class="appear d4 row" style="justify-content:center"><button class="btn primary lg" data-a="next">Back to Status</button></div></div></div>`;
}
function ovTrial(id){
  const t=S.data.trials.find(x=>x.id===id);
  return `<div class="scrim" data-a="close"><div class="sheet win" role="dialog" aria-modal="true" aria-label="${t.name}" data-stop="1" style="${ac(t.attr)}"><div class="winhead"><span class="gem"></span><h3>Rank trial</h3><span class="aside">${t.state==="open"?"Unsealed":t.state==="sealed"?"Sealed":"Locked"}</span></div><div class="winbody stack"><div class="row">${attrTag(t.attr)}</div><h2 class="h1" style="font-size:32px">${t.name}</h2><p class="lede" style="margin:0">${esc(t.desc)}</p><div class="banner"><div class="small dim">Reward</div>${esc(t.reward)}</div>${t.state!=="open"?`<p class="small dim" style="margin:0">${esc(t.req)}</p>`:`<p class="small dim" style="margin:0">If you don't clear it, nothing is lost. The System records what broke down and sends targeted quests before you try again.</p>`}<div class="row">${t.state==="open"?`<button class="btn primary lg" data-a="schedTrial">Schedule for Tue 10 Nov, 20:00</button>`:""}<button class="btn ghost" data-a="close">Close</button></div></div></div></div>`;
}

/* ===== Design notes ===== */
const NOTES={
  status:["The North Star sits above everything as direction, not as a score.","Core quests today span Wealth and Health. Life quests use protected time (gym), not the focus budget.","The Connection notice appears because Connection is set to Maintain and has been quiet past its threshold. Dormant attributes never trigger it.","Tap any radar axis or attribute row to open that attribute."],
  attributes:["Attributes are the top of the information architecture: each has its own identity colour and glyph, skill tree, quests, XP, development score and history.","Development (the radar) moves only on evidence. XP and level move on effort.","Specialisations (e.g. Graphs under Earning Power) are where evidence attaches. Each piece of evidence is credited to exactly one place.","Character uses pattern evidence (consistency, returns after breaks) so it never double-counts quest content.","Intimacy is private by default; Mental Well-being is self-reported and never diagnosed."],
  quests:["Main quests are grouped by their primary attribute and can list attributes they also build, without double-counting evidence.","Character has no main quest by design.","Trials gate rank in each attribute."],
  chronicle:["The weekly report shows evidence by attribute and comments on balance relative to your priorities, never against an equal split.","Reflection prompts ask about attributes and your North Star."],
  player:["North Star, values and aspiration are editable and steer quest suggestions.","Attribute priorities: Focus (max 2), Grow, Maintain, Dormant. Changing them re-weights the planner and is logged.","Privacy controls live here."],
  recovery:["No backlog, no lost level, no decay.","Returning after a break becomes evidence for Character › Resilience."],
  onboarding:["Order: North Star → attribute priorities → main quest → interpretation → development areas → capacity.","35 skills would overwhelm onboarding, so you only choose areas to awaken. The rest stay undiscovered.","Self-ratings are unverified until calibration quests measure them."],
  run:["Focus mode removes everything except the quest, the clock and its clear conditions."],
  debrief:["'How did you get there' is only asked for problem-solving quests."],
  reward:["XP goes to the quest's attribute and to the Player total. The evidence card names the single skill it was credited to."],
  skilladv:["The biggest celebration is reserved for evidence-backed advances, and it shows the attribute's development moving."]
};

/* ===== Render ===== */
let lastMsg="", tickT;
function render(){
  document.documentElement.className="dir-"+S.dir;
  const app=document.getElementById("app");
  const views={status:vStatus,attributes:vAttributes,quests:vQuests,chronicle:vChronicle,player:vPlayer,recovery:vRecovery,onboarding:vOnboarding};
  app.innerHTML=(views[S.route]||vStatus)();
  const ov=document.getElementById("ov"); const o=S.overlay;
  ov.innerHTML=!o?"":o.type==="brief"?ovBrief(o.id):o.type==="run"?ovRun():o.type==="debrief"?ovDebrief():o.type==="reward"?ovReward(o.r):o.type==="skilladv"?ovSkillAdv(o.o):o.type==="dailyclear"?ovDailyClear():o.type==="trial"?ovTrial(o.id):"";
  const nk=o?({run:"run",debrief:"debrief",reward:"reward",skilladv:"skilladv"}[o.type]||S.route):S.route;
  document.getElementById("pc").innerHTML=protoPanel()+(S.notes&&NOTES[nk]?`<aside class="notesdrawer" aria-label="Design notes"><h5>Design notes · ${nk}</h5><ul>${NOTES[nk].map(n=>`<li>${esc(n)}</li>`).join("")}</ul></aside>`:"");
  const sm=document.getElementById("sysmsg"); if(sm){ const t=sysText(); if(t!==lastMsg){ typeIt(sm,t); lastMsg=t; } else sm.innerHTML=esc(t)+'<span class="cur"></span>'; }
  if(S.route==="onboarding"){ const tl=document.getElementById("tl1")||document.getElementById("tl2")||document.getElementById("tl3"); if(tl) typeIt(tl, tl.id==="tl1"?"[System] A new Player has been detected.":tl.id==="tl2"?"[System] Interpreting your ambition…":"[System] Registration complete."); }
  if(o&&o.type==="reward") countUp(document.getElementById("xpcount"),o.r.xp);
  if(o&&o.type==="run") tick();
  if(o&&o.type==="brief"){ const b=ov.querySelector('[data-a="start"]'); b&&b.focus(); }
}
function typeIt(el,text){ clearInterval(el._t); if(matchMedia("(prefers-reduced-motion: reduce)").matches||S.dir==="w"){ el.innerHTML=esc(text)+'<span class="cur"></span>'; return; } let i=0; el._t=setInterval(()=>{ i+=2; el.innerHTML=esc(text.slice(0,i))+'<span class="cur"></span>'; if(i>=text.length) clearInterval(el._t); },22); }
function countUp(el,to){ if(!el) return; const st=performance.now(); const f=t=>{ const k=Math.min(1,(t-st)/900); el.textContent="+"+Math.round(to*(1-Math.pow(1-k,3))); if(k<1) requestAnimationFrame(f); }; requestAnimationFrame(f); }
function protoPanel(){
  const sc=[["new","New player"],["day47","Day 47"],["lowenergy","Low-energy day"],["recovery","Back after 3 days"]];
  return `<div class="proto"><button class="pill" data-a="proto" aria-expanded="${S.protoOpen}">Prototype controls</button>${S.protoOpen?`<div class="panel" role="dialog" aria-label="Prototype controls"><div><h4>Visual direction</h4><div class="opts">${[["a","A · Holo"],["b","B · Obsidian"],["w","Low-fi wireframe"]].map(d=>`<button class="o" data-a="dir" data-v="${d[0]}" aria-pressed="${S.dir===d[0]}">${d[1]}</button>`).join("")}</div></div><div><h4>Scenario</h4><div class="opts">${sc.map(d=>`<button class="o" data-a="scen" data-v="${d[0]}" aria-pressed="${S.scenario===d[0]}">${d[1]}</button>`).join("")}</div></div><div><h4>Review</h4><div class="opts"><button class="o" data-a="notes" aria-pressed="${S.notes}">Design notes</button><button class="o" data-a="scen" data-v="${S.scenario==="day1"?"day47":S.scenario}">Reset scenario</button></div></div><p>Sample data is fictional seed data for one player. Nothing is saved.</p></div>`:""}</div>`;
}
function tick(){ clearInterval(tickT); const upd=()=>{ const R=S.run; if(!R) return clearInterval(tickT); const el=document.getElementById("timer"); if(!el) return; const secs=Math.floor((R.acc+(R.paused?0:(Date.now()-R.t0)))/1000); el.textContent=String(Math.floor(secs/60)).padStart(2,"0")+":"+String(secs%60).padStart(2,"0"); const f=document.getElementById("ringf"); if(f) f.style.width=Math.min(100,secs/(R.min*60)*100)+"%"; }; upd(); tickT=setInterval(upd,500); }
function toast(t){ const d=document.createElement("div"); d.className="toast"; d.setAttribute("role","status"); d.textContent=t; document.body.appendChild(d); setTimeout(()=>d.remove(),2800); }

/* ===== Quest resolution: XP per attribute, single-credit evidence, adaptation ===== */
function gainXP(a,xp){ const p=S.data.player; let levelUp=false, attrUp=false; a.xp+=xp; while(a.xp>=a.xpNext){ a.lv++; a.xpBase=a.xpNext; a.xpNext+=Math.round((a.xpNext-a.xpBase||200)*1.1)+150; attrUp=true; } p.xp+=xp; while(p.xp>=p.xpNext){ p.level++; p.xpBase=p.xpNext; p.xpNext+=400; levelUp=true; } return {levelUp,attrUp}; }
function resolve(){
  const D=S.db; const q=D.q; const a=attr(q.attr); const isCal=q.id&&q.id.startsWith("cal"); const solving=q.attr==="WLT"&&!isCal&&q.kind!=="explore";
  const mult={none:1,hint:.75,solution:.5}[D.help||"none"]; const om={cleared:1,partial:.5,no:0}[D.outcome];
  const lines=[[`Base · ${q.diff}, ${q.min} min`,`${q.xp}`]]; let xp=Math.round(q.xp*om*(solving?mult:1));
  if(D.outcome==="no"){ xp=15; lines.push(["Showing up and recording honestly","15"]); }
  else { if(D.outcome==="partial") lines.push(["Partly cleared","×0.5"]); if(isCal) lines.push(["Calibration: hints don't reduce XP","×1.0"]); else if(solving&&D.help&&D.help!=="none") lines.push([D.help==="hint"?"Used a hint":"Needed the solution",`×${mult}`]); else if(solving) lines.push(["Solved on your own","×1.0"]); }
  S.qs[q.id]={status:D.outcome==="no"?"failed":D.outcome,xp};
  const P=plan(); const coreIds=P.core.map(c=>c.id); const coreDone=coreIds.length&&coreIds.every(id=>["cleared","partial"].includes(S.qs[id]?.status));
  if(coreDone && !S.dailyCleared && coreIds.includes(q.id)){ xp+=30; lines.push(["Daily quest cleared","+30"]); }
  lines.push(["Total",`+${xp} XP`]); S.qs[q.id].xp=xp;
  const {levelUp,attrUp}=gainXP(a,xp); a.lastEv=0;
  const evidence=[], adapt=[]; let adv=null; let credit=`${a.name}${q.path?" › "+q.path:""}`;
  if(q.spec==="graphs"){
    const f=findSkill("graphs"); const g=f.sp; const n=q.scoped?1:2; const solved=D.outcome==="cleared"?n:D.outcome==="partial"?1:0; const indep=D.help==="none"?solved:0;
    evidence.push(D.outcome==="no"?"Graphs: attempt logged, no solve":`Graphs: ${solved} medium solve${solved>1?"s":""} ${D.help==="none"?"on your own":D.help==="hint"?"with a hint":"after reading the solution"}, ${D.minutes} min`);
    g.next.have=Math.min(7,g.next.have+indep); evidence.push(`Independent: ${g.next.have} of your last 7 mediums (rule needs ${g.next.need})`);
    g.evidence.unshift(["Nov 8",q.problems[0],"Medium",indep?"Independent":D.help==="hint"?"Hint":"Solution",D.minutes+"m"]);
    if(g.next.have>=g.next.need && g.state===3){ const old=g.next.have; g.state=4; g.near=false; g.next={to:5,rule:"Use graph modelling in a real interview or production task",have:0,need:1};
      S.data.trials[0].state="open"; const from=a.score; a.score+=3; a.hist[a.hist.length-1]=a.score; S.data.mainQuests[0].chapters[1].cond[0][1]=1; S.justAdvanced="earning"; S.attrSel="WLT"; S.skillSel="earning"; S.specSel="graphs";
      g.summary="20 solved · 13 independent · median medium solve 26 min";
      adv={id:"graphs",attr:"WLT",name:"Graphs",from:"Practicing",to:"Capable",proof:`${old} of your last 7 unseen medium graph problems solved on your own. Rule: 5 of 7.`,scoreFrom:from,scoreTo:a.score,unlock:"Trial of Graphs, a 45-minute timed test toward Wealth rank C"};
      S.data.log.unshift({d:"Nov 8",attr:"WLT",what:"Graphs advanced to Capable",chg:"Graph practice: 4 → 2 sessions a week",why:[`${old} of last 7 medium graph solves independent`],exp:"Freed time goes to DP, your weakest Earning Power specialisation"});
      adapt.push("Graph practice drops from 4 to 2 sessions a week. The freed time goes to DP."); S.msg="Graphs advanced. Wealth development rose and the Trial of Graphs is unsealed.";
    }
  } else if(q.spec==="pgindex"){ const s=findSkill("pgindex").sp; if(D.outcome!=="no") s.next.have=Math.min(s.next.need,s.next.have+1); s.evidence.unshift(["Nov 8","Index Autopsy: skipped composite index","Intermediate",D.outcome==="cleared"?"Done":"Partial",D.minutes+"m"]); evidence.push(`PostgreSQL Indexing: slow query diagnosed (${s.next.have} of ${s.next.need} toward Practicing)`); evidence.push("Tagged as prep for your Nov 20 mock interview"); }
  else if(q.spec==="fivek"){ const s=findSkill("fivek").sp; s.evidence.unshift(["Nov 8","Tempo run 25 min",D.outcome==="cleared"?"5:24/km":"5:38/km","Logged",D.minutes+"m"]); evidence.push(`Endurance › 5K pace: tempo session logged (${D.outcome==="cleared"?"5:24/km":"below target pace"})`); }
  else if(q.spec==="tradeoffs"){ const s=findSkill("tradeoffs").sp; if(D.outcome==="cleared") s.next.have=Math.min(s.next.need,s.next.have+1); evidence.push(`Communication › Explaining trade-offs: ${s.next.have} of ${s.next.need} explain-aloud sessions`); evidence.push("Not credited to Earning Power, even though the topic is technical"); }
  else if(q.id==="q-call"){ const s=findSkill("family").s; s.ev="Call logged Nov 8 · restarting the weekly rhythm"; S.snoozed.CON=true; evidence.push("Connection › Family: call logged. Weekly rhythm restarted (1 of 8)"); adapt.push("Connection's quiet notice is cleared. Next week offers one call at the same time."); }
  else if(isCal){ const sk=a.skills.find(s=>s.specs)||a.skills[0]; const meas=D.outcome==="no"?1:{none:3,hint:2,solution:1}[D.help||"none"]; if(sk){ sk.unverified=false; sk.state=meas; } a.score=Math.max(a.score,meas*4); a.trend="measured"; evidence.push(`${a.name} › ${sk?sk.name:"baseline"}: calibration measured ${STATES[meas]}`); evidence.push("Tomorrow's quests here start from the measured state"); }
  else evidence.push(`${credit}: ${q.title} recorded, ${D.minutes} min`);
  if(D.feel==="easy") adapt.push("The next quest like this gets harder, not longer.");
  if(D.feel==="hard") adapt.push("Difficulty held for this skill, and a short prerequisite review comes first.");
  if(D.minutes>D.est*1.25) adapt.push(`Estimates for quests like this rise from ${D.est} to ${Math.round(D.minutes/5)*5} minutes.`);
  if(D.minutes<D.est*0.7) adapt.push(`Estimates for quests like this drop to ${Math.round(D.minutes/5)*5} minutes.`);
  if(D.reason==="Low energy"||D.reason==="Not enough time") adapt.push("Tomorrow starts 15 minutes lighter. Nothing carries over.");
  if(D.reason==="Missing a prerequisite") adapt.push("A prerequisite review quest is added before the next attempt.");
  if(D.reason==="Too difficult") adapt.push("The next attempt drops one difficulty step.");
  const queue=[]; if(adv) queue.push({type:"skilladv",o:adv});
  if(coreDone && !S.dailyCleared){ S.dailyCleared=true; queue.push({type:"dailyclear"}); if(!S.msg) S.msg="Daily quest cleared. A sealed quest has opened."; }
  S.queue=queue; S.overlay={type:"reward",r:{xp,lines,evidence,adapt,levelUp,attrUp,attr:q.attr,credit,outcome:D.outcome,after:queue.length>0}};
}

/* ===== Actions ===== */
function startQuest(q,min){ S.run={id:q.id,q,min,t0:Date.now(),acc:0,paused:false,chk:{},stuck:false}; S.overlay={type:"run"}; S.skip=null; }
function setPriority(id,p){ const a=attr(id); if(p==="Focus" && a.priority!=="Focus" && S.data.attrs.filter(x=>x.priority==="Focus").length>=2){ toast("Two Focus attributes at most. Move one to Grow first."); return; } const old=a.priority; a.priority=p; if(p==="Dormant") S.snoozed[id]=true; else delete S.snoozed[id];
  S.data.log.unshift({d:"Nov 8",attr:id,what:`${a.name} priority changed`,chg:`${old} → ${p}`,why:["You changed it on the "+(S.route==="player"?"Player":"Attributes")+" screen"],exp:p==="Dormant"?"No quests or nudges for "+a.name+". Progress is kept":p==="Focus"?"More of tomorrow's quest time goes to "+a.name:"The planner re-weights from tomorrow"}); toast(`${a.name}: ${p}. Tomorrow's plan will reflect it.`); }
const A={
  nav:(v,el)=>{ S.route=v; if(el.dataset.t){ if(v==="quests") S.questTab=el.dataset.t; if(v==="chronicle") S.chronTab=el.dataset.t; } S.overlay=null; try{history.replaceState(null,"","#"+v);}catch(e){} window.scrollTo(0,0); },
  openAttr:v=>{ S.route="attributes"; S.attrSel=v; S.skillSel=null; S.specSel=null; S.addingSkill=false; try{history.replaceState(null,"","#attributes");}catch(e){} window.scrollTo(0,0); },
  openMq:v=>{ S.route="quests"; S.questTab="main"; S.mqSel=v; },
  dir:v=>{S.dir=v;}, proto:()=>{S.protoOpen=!S.protoOpen;}, notes:()=>{S.notes=!S.notes;},
  scen:v=>{ const keep={dir:S.dir,notes:S.notes}; clearInterval(tickT); S=freshState(v,keep.dir); S.notes=keep.notes; S.protoOpen=true; lastMsg=""; },
  time:v=>{S.time=+v; S.msg=null; toast("Plan updated for "+v+" focus minutes");},
  energy:v=>{S.energy=v; S.msg=null; toast("Plan updated for "+v+" energy");},
  open:v=>{S.overlay={type:"brief",id:v}; S.skip=null;}, close:()=>{S.overlay=null; S.skip=null;},
  sealed:()=>toast("Clear today's core quests to open this one."), lockedq:()=>toast("Clear Graph Gate first. This one tests whether the pattern transfers."),
  toast:v=>{ toast(v); return "norender"; },
  skip:v=>{S.skip=v;},
  skipWhy:v=>{ const id=S.skip; const q=S.cands.find(c=>c.id===id); S.qs[id]={status:"skipped",reason:v}; S.data.log.unshift({d:"Nov 8",attr:q.attr,what:`${q.title} moved to tomorrow`,chg:`Reason: ${v}`,why:["You chose to skip it today"],exp:v==="Too hard right now"?"Next attempt starts one difficulty step lower":"Rescheduled once. After two moves the System asks whether to redesign it"}); S.overlay=null; S.skip=null; toast(`Moved to tomorrow. Reason noted: ${v.toLowerCase()}.`); },
  start:v=>{ const q=questById(v); startQuest(q,q.min); },
  minclear:v=>{ const m=MIN_CLEAR.find(x=>x.id===v); startQuest({...m,kind:"min",diff:"Minimum",xp:20,clear:[m.sub],format:"Minimum clear"},m.min); },
  pause:()=>{ const R=S.run; if(R.paused){R.t0=Date.now(); R.paused=false;} else {R.acc+=Date.now()-R.t0; R.paused=true;} },
  ff:()=>{ S.run.acc+=50*60*1000; }, chk:(v,el)=>{ S.run.chk[v]=el.checked; return "norender"; },
  stuck:()=>{ S.run.stuck=!S.run.stuck; }, stuckHint:()=>{ S.run.hint=true; S.run.usedHint=true; }, stuckSmaller:()=>{ S.run.smaller=true; },
  stuckBlock:()=>{ A.finish(); S.db.outcome="no"; S.db.reason="Missing a prerequisite"; },
  finish:()=>{ const R=S.run; const ms=R.acc+(R.paused?0:Date.now()-R.t0); let mins=Math.max(5,Math.round(ms/60000/5)*5); if(ms<60000) mins=Math.max(5,Math.round(R.min*0.85/5)*5); clearInterval(tickT); S.db={id:R.q.id,q:R.q,minutes:mins,est:R.min,outcome:null,help:R.usedHint?"hint":null,feel:null,reason:null}; S.run=null; S.overlay={type:"debrief"}; },
  dbSet:v=>{ const [k,val]=v.split("|"); S.db[k]=val; if(k==="outcome"&&val==="cleared") S.db.reason=null; },
  dbTime:v=>{ S.db.minutes=Math.max(5,S.db.minutes+(+v)); },
  dbSubmit:()=>{ const q=S.db.q; if(q.kind==="min"){ S.qs[q.id]={status:"cleared",xp:20}; gainXP(attr(q.attr),20); S.overlay={type:"reward",r:{xp:20,lines:[["Minimum clear","+20"],["Total","+20 XP"]],evidence:[`${q.title} recorded`,"Continuity kept for today"],adapt:["Tomorrow uses your normal capacity unless you check in otherwise."],attr:q.attr,credit:attrName(q.attr),outcome:"cleared"}}; S.queue=[]; S.msg="Minimum clear done. The day counts."; return; } resolve(); },
  next:()=>{ S.overlay=S.queue.shift()||null; if(!S.overlay && S.dailyCleared && !S.revealed){ S.revealed=true; S.justRevealed=true; setTimeout(()=>{S.justRevealed=false;},1500); } if(!S.overlay && !["status","attributes"].includes(S.route)) S.route="status"; },
  viewSkill:()=>{ S.route="attributes"; S.overlay=S.queue.shift()||null; if(!S.overlay&&S.dailyCleared) S.revealed=true; },
  skill:v=>{ S.skillSel=v; S.specSel=null; S.justAdvanced=null; }, spec:v=>{ S.specSel=v; },
  toggleAdd:()=>{ S.addingSkill=!S.addingSkill; },
  addSkill:()=>{ const el=document.getElementById("newSkill"); const name=(el&&el.value.trim())||""; if(name.length<2){ toast("Give the skill a name first."); return "norender"; } const a=attr(S.attrSel); const id="c"+Date.now(); a.skills.push({id,name,state:1,unverified:true,ev:"Added by you. Self-rated until you have evidence."}); S.skillSel=id; S.addingSkill=false; toast(`${name} added to ${a.name}.`); },
  awaken:v=>{ const f=findSkill(v); f.s.undiscovered=false; f.s.state=1; f.s.unverified=true; f.s.ev="Awakened today. The System may now suggest side quests for it."; toast(`${f.s.name} awakened.`); },
  setPrio:v=>{ const [id,p]=v.split("|"); setPriority(id,p); },
  acceptNudge:v=>{ if(v==="CON"){ S.callAdded=true; S.snoozed.CON=true; S.route="status"; toast("Call Home added to today, after dinner. Optional."); } else { S.snoozed[v]=true; toast(`A short ${attrName(v)} side quest will be offered tomorrow.`); } },
  snooze:v=>{ S.snoozed[v]=true; toast(`OK. The System won't mention ${attrName(v)} again this week.`); },
  setDormant:v=>{ setPriority(v,"Dormant"); },
  qtab:v=>{S.questTab=v;}, mq:v=>{S.mqSel=v;}, ctab:v=>{S.chronTab=v;},
  trial:v=>{S.overlay={type:"trial",id:v};}, schedTrial:()=>{ S.overlay=null; toast("Trial of Graphs scheduled for Tue 10 Nov at 20:00. 45 minutes."); },
  refE:v=>{S.reflect.energy=+v;}, saveReflect:()=>{ toast("Reflection saved. Next week's plan will use it."); return "norender"; },
  unrest:()=>{ S.rest=false; },
  newmq:()=>{ const f=freshState().ob; S.ob={...f,mode:"add",step:3,prio:Object.fromEntries(S.data.attrs.map(a=>[a.id,a.priority]))}; S.route="onboarding"; },
  recReason:v=>{S.rec.reason=v;}, recNext:v=>{ if(v==="skip") S.rec.reason="break"; S.rec.step=1; },
  recGo:()=>{ S.mode="recovery"; S.route="status"; lastMsg=""; }, recRest:()=>{ S.rest=true; S.route="status"; },
  // onboarding
  obNext:()=>{ const O=S.ob;
    if(O.step===3){ const t=O.text; O.tpl=Object.keys(TEMPLATES).find(k=>k!=="eng"&&TEMPLATES[k].match.test(t)&&!TEMPLATES.eng.match.test(t))||"eng"; const T=TEMPLATES[O.tpl]; O.criteria=[...T.criteria]; O.interpreted=false; O.step=4; setTimeout(()=>{ O.interpreted=true; if(S.route==="onboarding"&&S.ob===O) render(); },1600); return; }
    if(O.step===4){ const T=TEMPLATES[O.tpl]; if(!O.areas[T.attr]) O.areas[T.attr]=[T.skill];
      if(O.mode==="add"){ S.data.mainQuests.push({id:"mq"+Date.now(),attr:T.attr,skill:T.skill,title:O.text.length<90?O.text:T.title,why:"Added today.",target:O.months+" months",daysLeft:+O.months*30,status:"Active",forecast:"Forecast appears after 2 weeks of evidence",forecastWhy:"The System needs real data before it predicts anything.",chapters:T.chapters.map((c,i)=>({n:["I","II","III","IV","V"][i],name:c,state:i===0?"cur":"next",cond:[[i===0?"Clear calibration quests":"Drafted when the previous chapter clears",0]]}))}); S.mqSel=S.data.mainQuests[S.data.mainQuests.length-1].id; S.route="quests"; S.questTab="main"; toast(`Main quest added under ${attrName(T.attr)}. The planner rebalances from tomorrow.`); return; } }
    O.step++; },
  obBack:()=>{ const O=S.ob; if(O.mode==="add"&&O.step===3){ S.route="quests"; return; } O.step=Math.max(0,O.step-1); },
  obNsEx:()=>{ S.ob.ns=PURPOSE.statement; if(!S.ob.values.length) S.ob.values=[...PURPOSE.values]; },
  obVal:v=>{ const a=S.ob.values; const i=a.indexOf(v); if(i>=0) a.splice(i,1); else if(a.length<3) a.push(v); else toast("Three values at most. Remove one first."); },
  obPrio:v=>{ const [id,p]=v.split("|"); if(p==="Focus" && S.ob.prio[id]!=="Focus" && Object.values(S.ob.prio).filter(x=>x==="Focus").length>=2){ toast("Two Focus attributes at most."); return; } S.ob.prio[id]=p; },
  obEx:v=>{ S.ob.text=v; }, obRmCrit:v=>{ S.ob.criteria.splice(+v,1); },
  obArea:v=>{ const [id,n]=v.split("|"); const a=S.ob.areas[id]=S.ob.areas[id]||[]; const i=a.indexOf(n); if(i>=0) a.splice(i,1); else a.push(n); },
  obBase:v=>{ const [k,i]=v.split("|"); S.ob.baseline[k]=+i; },
  obWk:v=>{S.ob.wk=+v;}, obWe:v=>{S.ob.we=+v;}, obSlot:v=>{ S.ob.slots[v]=S.ob.slots[v]?0:1; },
  obFinish:()=>{ buildDay1(); }
};
function buildDay1(){
  const O=S.ob; const T=TEMPLATES[O.tpl||"eng"]; const keepDir=S.dir, keepNotes=S.notes;
  S=freshState("day1",keepDir); S.notes=keepNotes; lastMsg="";
  if(O.ns.trim()) S.purpose={statement:O.ns.trim(),values:O.values.length?O.values:["Growth"],aspiration:O.asp||"Set during awakening."};
  S.data.player={name:"Dheeraj",title:"Newly awakened",titleWhy:"Every Player starts here",level:1,xp:0,xpNext:400,xpBase:0,rank:"E",day:1,continuity:"Day 1"};
  S.data.attrs.forEach(a=>{ a.priority=O.prio[a.id]; const chosen=O.areas[a.id]||[]; a.lv=1; a.xp=0; a.xpBase=0; a.xpNext=200; a.lastEv=0; a.evWeek=0; a.trend="self-rated"; a.hist=[0,0,0,0,0,0,0];
    a.skills=a.skills.map(s=>{ const on=chosen.includes(s.name); const b=s.name===T.skill?Math.max(...T.specs.map(x=>O.baseline[x]??0)):null; const st=on?(b!=null?[1,1,2,3][b]:1):0;
      return {id:s.id,name:s.name,state:st,unverified:on,undiscovered:!on&&!s.private,private:s.private,pattern:s.pattern,sensitive:s.sensitive,ev:on?"Self-rated during awakening. Quests will measure it.":undefined,specs:s.name===T.skill?T.specs.map((x,i)=>({id:"sp"+i,name:x,state:[1,1,2,3][O.baseline[x]??0]})):undefined}; });
    if(T.attr===a.id && !a.skills.find(s=>s.name===T.skill)){ a.skills[0].undiscovered=false; }
    a.score=a.skills.reduce((t,s)=>t+(s.undiscovered?0:s.state*2),0); a.hist[6]=a.score; });
  const ma=attr(T.attr);
  S.cands=[
    {id:"cal0",kind:"core",title:`Calibration: ${T.specs[0]}`,sub:O.tpl==="eng"?"Three problems: one easy, two medium. Use a hint whenever you'd need one.":`A short, honest test of ${T.specs[0].toLowerCase()}`,attr:T.attr,path:`${T.skill} › ${T.specs[0]}`,diff:"Calibration",min:O.tpl==="eng"?45:30,minLow:20,score:.9,format:"Calibration",why:"Self-ratings are guesses. This measures where you actually are so tomorrow's quests fit you.",clear:["Do it at a normal pace, no preparation","Note anything you had to look up"],xp:60},
    {id:"cal1",kind:"core",title:`Calibration: ${T.specs[1]}`,sub:O.tpl==="eng"?"Sketch a URL shortener for 20 minutes, then list what you weren't sure about":`A second short test, for ${T.specs[1].toLowerCase()}`,attr:T.attr,path:`${T.skill} › ${T.specs[1]}`,diff:"Calibration",min:O.tpl==="eng"?25:20,minLow:15,score:.8,format:"Calibration",why:"A second measurement so the System doesn't over-trust one data point.",clear:["Work without references","Write down where you got stuck"],xp:60},
    ...(O.prio.HLT!=="Dormant"&&O.slots["Gym 19:30"]&&T.attr!=="HLT"?[{id:"q-walk",kind:"side",slot:"Gym · 19:30",title:"Baseline walk-run",sub:"20 minutes at a pace you could hold a conversation at",attr:"HLT",path:"Endurance",diff:"Easy",min:20,score:.5,format:"Train",why:"Optional. Gives Health a measured starting point too.",clear:["Note distance and how you felt"],xp:30,offerOnly:false}]:[]),
    {id:"q-draw",kind:"explore",title:"Write your why",sub:"Two lines on why your North Star matters to you, written by hand",attr:"WIS",path:"Perspective",diff:"Exploration",min:10,score:.4,format:"Reflect",why:"You'll see it again on slow weeks.",clear:["Two lines are enough"],xp:20}
  ];
  S.cands.forEach(c=>{ if(c.id==="q-walk"){ c.kind="side"; c.slot="Gym · 19:30"; } });
  S.data.mainQuests=[{id:"mq1",attr:T.attr,skill:T.skill,title:O.text.length<90&&O.text.length>8?O.text:T.title,why:`Serves your North Star: ${(O.values[0]||"Growth")}.`,target:O.months+" months",daysLeft:+O.months*30,status:"Active",forecast:"Forecast appears after 2 weeks of evidence",forecastWhy:"The System needs real data before it predicts anything.",chapters:T.chapters.map((c,i)=>({n:["I","II","III","IV","V"][i],name:c,state:i===0?"cur":"next",cond:i===0?[["Clear both calibration quests",0],["Seven days with a core quest cleared",0]]:[["Drafted when the previous chapter clears",0]]}))}];
  S.data.log=[{d:"Today",attr:T.attr,what:"First plan created",chg:`Focus time ${O.wk} min weekdays, ${O.we} min weekends`,why:["From your awakening answers",`Focus: ${ORDER.filter(id=>O.prio[id]==="Focus").map(attrName).join(", ")||"none set"}`],exp:"A realistic first week"}];
  S.data.trials=[]; S.cap=O.wk; S.time=O.wk; S.route="status"; S.attrSel=T.attr;
}

/* ===== Events ===== */
document.addEventListener("click",e=>{
  const el=e.target.closest("[data-a]"); if(!el) return;
  if(el.dataset.a==="close" && e.target.closest("[data-stop]") && !e.target.closest('button[data-a="close"]')) return;
  const fn=A[el.dataset.a]; if(!fn||el.disabled) return;
  if(el.tagName==="INPUT"){ fn(el.dataset.v,el); return; }
  e.preventDefault(); const r=fn(el.dataset.v,el); if(r!=="norender") render();
});
document.addEventListener("keydown",e=>{
  if(e.key==="Escape" && S.overlay && ["brief","trial"].includes(S.overlay.type)){ S.overlay=null; render(); }
  if((e.key==="Enter"||e.key===" ") && e.target.matches && e.target.matches("g[data-a]")){ e.preventDefault(); A[e.target.dataset.a](e.target.dataset.v,e.target); render(); }
  if(e.key==="Enter" && e.target.id==="newSkill"){ e.preventDefault(); A.addSkill(); render(); }
});
document.addEventListener("input",e=>{ const k=e.target.dataset?.in; if(!k) return; S.ob[k]=e.target.value; const g=document.getElementById("obGo"); if(g) g.disabled=S.ob.text.trim().length<=8; const g1=document.getElementById("obGo1"); if(g1) g1.disabled=!(S.ob.ns.trim().length>8&&S.ob.values.length); });
document.addEventListener("change",e=>{ const k=e.target.dataset?.in; if(k) S.ob[k]=e.target.value; });
window.addEventListener("hashchange",()=>{ const r=location.hash.replace("#",""); if(ROUTES.includes(r)&&r!==S.route&&S.route!=="onboarding"){ S.route=r; render(); } });
render();
