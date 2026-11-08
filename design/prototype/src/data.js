/* ===== Sample data (prototype only: fictional seed for one player) ===== */
/* Generic 7-state ladder for every skill. Domain rules (e.g. "interview-ready") live on each skill/specialisation. */
const STATES = ["Undiscovered","Aware","Learning","Practicing","Capable","Proven","Mastered"];
const STATE_HINT = ["Not part of your development yet","You know what it is","Building it with guidance","Doing it regularly, still uneven","Doing it reliably on your own","Demonstrated where it counts","Can teach it and perform under pressure"];
const PRIORITIES = ["Focus","Grow","Maintain","Dormant"];
const PRIORITY_HINT = {Focus:"Most of your quest time. Up to 2 attributes.",Grow:"Steady quests most weeks.",Maintain:"Light touch. The System nudges if it goes quiet.",Dormant:"No quests, no nudges. Progress is kept."};
const NEGLECT_DAYS = {Grow:10,Maintain:14};
const ORDER = ["HLT","WLT","WIS","CON","CHR","CTR"];

const PURPOSE = {
  statement:"Build a life of craft, freedom and the people I love.",
  values:["Craft","Freedom","Family"],
  aspiration:"In five years: a senior engineer at a company I respect, financially independent, and close to my parents."
};

const ENG = {
  player:{name:"Dheeraj", title:"Pattern Hunter", titleWhy:"Earned for 25 independent medium solves", level:21, xp:9480, xpNext:9800, xpBase:9200, rank:"D", day:47, continuity:"44 of 47 days active"},
  attrs:[
    {id:"HLT",name:"Health",epithet:"The body that carries everything else",color:"#4FE3A1",priority:"Grow",score:31,lv:9,xp:1180,xpBase:1040,xpNext:1300,trend:"+2 this week",lastEv:0,hist:[22,24,25,27,28,30,31],evWeek:6,
      skills:[
        {id:"strength",name:"Strength",state:4,rule:"3 sessions a week for 6 weeks running",ev:"18 sessions logged since Sep 23"},
        {id:"endurance",name:"Endurance",state:3,rule:"5K under 27:30",ev:"Best 5K 28:55 (Oct 31)",specs:[{id:"fivek",name:"5K pace",state:3,next:{to:4,rule:"5K under 27:30",have:0,need:1},summary:"Best 28:55 · improving about 25 s a fortnight",evidence:[["Nov 5","Tempo run 25 min","5:31/km","Logged","25m"],["Oct 31","5K time trial","28:55","Best","29m"]]}]},
        {id:"mobility",name:"Mobility",state:1},
        {id:"nutrition",name:"Nutrition",state:2,ev:"Protein target hit 4 of 7 days"},
        {id:"recovery",name:"Recovery",state:3,pattern:true,ev:"Slept 7h or more on 38 of 47 nights"},
        {id:"wellbeing",name:"Mental Well-being",state:2,sensitive:true,ev:"Mood check-ins on 30 days. The System tracks how you feel; it never diagnoses."}]},
    {id:"WLT",name:"Wealth",epithet:"Earning power and the freedom it buys",color:"#F4C25B",priority:"Focus",score:44,lv:14,xp:4120,xpBase:3900,xpNext:4300,trend:"+4 this week",lastEv:1,hist:[30,32,35,37,40,42,44],evWeek:17,
      skills:[
        {id:"earning",name:"Earning Power",state:3,rule:"Capable when 6 specialisations are Capable or above",ev:"Main quest: interview-ready for ₹40L+ roles",specs:[
          {id:"arrays",name:"Arrays & Hashing",state:4},
          {id:"trees",name:"Trees & BST",state:3},
          {id:"graphs",name:"Graphs",state:3,near:true,next:{to:4,rule:"5 of your last 7 unseen medium solves independent",have:4,need:5},summary:"18 solved · 11 independent · 4 with a hint · 3 needed the solution · median medium solve 26 min",
            evidence:[["Nov 6","Course Schedule II","Medium","Independent","26m"],["Nov 5","Pacific Atlantic Water Flow","Medium","Independent","31m"],["Nov 3","Network Delay Time","Medium","Hint","44m"],["Nov 1","Rotting Oranges","Medium","Independent","22m"],["Oct 30","Clone Graph","Medium","Independent","19m"],["Oct 28","Word Ladder","Hard","Solution","60m"],["Oct 27","Number of Islands","Medium","Independent","17m"]]},
          {id:"dp",name:"Dynamic Programming",state:2,weak:true,next:{to:3,rule:"3 independent 1-D DP solves",have:1,need:3},summary:"9 attempted · 1 independent",evidence:[["Nov 4","House Robber II","Medium","Hint","38m"],["Nov 2","Coin Change","Medium","Solution","50m"]]},
          {id:"sysdesign",name:"System Design",state:3,next:{to:4,rule:"3 full designs reviewed with no major gaps",have:1,need:3},evidence:[["Nov 4","URL shortener","Intermediate","Reviewed","45m"]]},
          {id:"pgindex",name:"PostgreSQL Indexing",state:2,weak:true,next:{to:3,rule:"Diagnose 3 slow queries and explain the fix",have:1,need:3},summary:"Flagged by your Oct 30 mock interview (indexing 2/5)",evidence:[["Nov 2","EXPLAIN ANALYZE walkthrough","Concept","Done","30m"]]},
          {id:"api",name:"API Design",state:4},
          {id:"proddebug",name:"Production Debugging",state:4},
          {id:"interviewing",name:"Interviewing",state:2,next:{to:3,rule:"Score 3/5 or better in a full mock",have:0,need:1}}]},
        {id:"finlit",name:"Financial Literacy",state:2},
        {id:"investing",name:"Investing",state:3,rule:"Invest on schedule 6 months running",ev:"Monthly SIP on schedule for 5 of 6 months"},
        {id:"entre",name:"Entrepreneurship",state:0,undiscovered:true},
        {id:"findisc",name:"Financial Discipline",state:4,pattern:true,ev:"Spending within budget (±5%) for 4 months"}]},
    {id:"WIS",name:"Wisdom",epithet:"Seeing clearly and thinking well",color:"#62A8FF",priority:"Grow",score:28,lv:8,xp:960,xpBase:880,xpNext:1080,trend:"+1",lastEv:2,hist:[21,22,24,25,26,27,28],evWeek:4,
      skills:[
        {id:"knowledge",name:"Knowledge",state:3,ev:"2 books finished since Sep 23"},
        {id:"critical",name:"Critical Thinking",state:3},
        {id:"decisions",name:"Decision-making",state:2,ev:"Decision journal: 6 entries, 2 reviewed after the outcome"},
        {id:"communication",name:"Communication",state:3,specs:[{id:"tradeoffs",name:"Explaining trade-offs",state:3,next:{to:4,rule:"5 explain-aloud sessions with no major gaps",have:2,need:5},evidence:[["Nov 3","Explain: CAP theorem","5 min","2 gaps","10m"]]},{id:"writing",name:"Technical writing",state:2}]},
        {id:"creativity",name:"Creativity",state:1},
        {id:"perspective",name:"Perspective",state:1}]},
    {id:"CON",name:"Connection",epithet:"The people who make it worth it",color:"#FF86B0",priority:"Maintain",score:17,lv:5,xp:420,xpBase:380,xpNext:520,trend:"no change",lastEv:19,hist:[15,16,17,17,17,17,17],evWeek:0,
      skills:[
        {id:"family",name:"Family",state:3,rule:"A real conversation with your parents every week for 8 weeks",ev:"Weekly call kept for 4 weeks, then stopped on Oct 20"},
        {id:"friendship",name:"Friendship",state:2},
        {id:"intimacy",name:"Intimacy",state:0,private:true},
        {id:"empathy",name:"Empathy",state:2},
        {id:"socialint",name:"Social Intelligence",state:1},
        {id:"community",name:"Community",state:0,undiscovered:true}]},
    {id:"CHR",name:"Character",epithet:"Who you are when it's hard",color:"#B392FF",priority:"Grow",score:34,lv:10,xp:1350,xpBase:1240,xpNext:1480,trend:"+2",lastEv:0,hist:[24,26,28,29,31,33,34],evWeek:5,pattern:true,
      skills:[
        {id:"discipline",name:"Discipline",state:4,pattern:true,ev:"44 of 47 days active · core quests started before 9 pm on 39 days"},
        {id:"integrity",name:"Integrity",state:2,ev:"Weekly reviews: 9 of 10 commitments kept"},
        {id:"courage",name:"Courage",state:2,ev:"Asked for feedback after 2 mock interviews"},
        {id:"resilience",name:"Resilience",state:3,pattern:true,ev:"Came back within 2 days after each of your 3 breaks"},
        {id:"accountability",name:"Accountability",state:3,ev:"Every quest that wasn't cleared was recorded as not cleared"},
        {id:"emoreg",name:"Emotional Regulation",state:2}]},
    {id:"CTR",name:"Contribution",epithet:"What you add to the world",color:"#FF9B5E",priority:"Dormant",score:9,lv:3,xp:210,xpBase:180,xpNext:300,trend:"dormant",lastEv:34,hist:[9,9,9,9,9,9,9],evWeek:0,
      skills:[
        {id:"creation",name:"Creation",state:2,ev:"1 open-source pull request merged (Sep)"},
        {id:"service",name:"Service",state:0,undiscovered:true},
        {id:"leadership",name:"Leadership",state:1},
        {id:"mentorship",name:"Mentorship",state:1},
        {id:"innovation",name:"Innovation",state:0,undiscovered:true},
        {id:"impact",name:"Impact",state:0,undiscovered:true}]}
  ],
  mainQuests:[
    {id:"mq1",attr:"WLT",skill:"Earning Power",also:["WIS"],title:"Become interview-ready for ₹40L+ backend and platform roles",why:"Freedom: a role where I build production systems with people better than me.",
     target:"31 Mar 2027",daysLeft:143,status:"Active",
     forecast:"Projected ready 12 Mar 2027, 19 days ahead of target",forecastWhy:"Based on your last 4 weeks: 5.8 evidence items a week and 2 specialisations advanced. Slips to 9 Apr if DP stays at its current pace.",
     chapters:[
      {n:"I",name:"Foundations",state:"done",cond:[["Arrays, API design and debugging at Capable",1],["Baseline mock interview taken",1]]},
      {n:"II",name:"Pattern mastery",state:"cur",cond:[["Graphs at Capable",0],["Trees at Capable",0],["DP at Practicing",0],["Trial of Graphs cleared",0],["30 independent medium solves",1]]},
      {n:"III",name:"Design fluency",state:"next",cond:[["System Design at Capable",0],["4 reviewed full designs",0]]},
      {n:"IV",name:"Interview gauntlet",state:"next",cond:[["3 mock interviews scoring 4/5 or better",0],["8 behavioral stories rehearsed",0]]},
      {n:"V",name:"The offer",state:"next",cond:[["20 targeted applications",0],["3+ active interview processes",0]]}]},
    {id:"mq2",attr:"HLT",skill:"Endurance",title:"Run 5 km in under 25 minutes",why:"Energy for the long haul, and proof I can train something patiently.",target:"28 Feb 2027",daysLeft:112,status:"Active",
     forecast:"Projected 26:40 by target at current pace",forecastWhy:"Best 5K 28:55 (Oct 31). The System is holding volume steady to protect sleep.",
     chapters:[{n:"I",name:"Base",state:"done",cond:[["3 runs a week for 4 weeks",1]]},{n:"II",name:"Tempo",state:"cur",cond:[["5K under 27:30",0],["6 tempo sessions",0]]},{n:"III",name:"Race pace",state:"next",cond:[["5K under 25:00",0]]}]},
    {id:"mq3",attr:"CON",skill:"Family",title:"A real conversation with my parents every week",why:"Family is one of my three values. Distance makes it easy to drift.",target:"Ongoing",daysLeft:null,status:"Active",
     forecast:"Paused: no call logged for 19 days",forecastWhy:"You kept it for 4 weeks, then it stopped when interview prep intensified. The System has suggested restarting with a short call.",
     chapters:[{n:"I",name:"Rhythm",state:"cur",cond:[["8 weeks in a row with a call",0],["4 weeks in a row",1]]}]},
    {id:"mq4",attr:"CTR",skill:"Creation",title:"Ship a production AI side project",why:"Parked until the job switch. The System issues no quests for it.",target:"—",daysLeft:null,status:"Dormant",chapters:[]}
  ],
  trials:[
    {id:"t-graph",name:"Trial of Graphs",attr:"WLT",state:"sealed",req:"Unseals when Graphs reaches Capable",desc:"45-minute timed set: two unseen medium graph problems, explaining your approach out loud. Clear by solving both in under 25 minutes each without hints.",reward:"Earning Power trial 1 of 3 toward Wealth rank C · Title: Graph Walker"},
    {id:"t-5k",name:"Trial of Pace",attr:"HLT",state:"locked",req:"Needs Endurance at Capable",desc:"An all-out 5K on a measured course.",reward:"Health rank C"},
    {id:"t-mock",name:"Mock Interview Gauntlet",attr:"WLT",state:"locked",req:"Chapter IV of your main quest",desc:"Three mock interviews in one week with an external interviewer.",reward:"Overall rank C requirement"}
  ],
  rankPath:{to:"C",req:[["Clear trials in 2 attributes",0,"0 of 2"],["12 skills or specialisations at Capable",1,"12 of 12"],["One external signal: a mock interview at 3/5 or better",0,"last: 2/5 on DB"]]},
  log:[
    {d:"Nov 7",attr:"WLT",what:"Raised graph difficulty",chg:"Graphs: medium → harder medium",why:["4 of your last 5 graph solves were independent","Median solve time fell from 34 to 26 minutes"],exp:"Keeps graphs challenging instead of adding more problems"},
    {d:"Nov 6",attr:"CON",what:"Suggested restarting your weekly call",chg:"Connection: notice raised (Maintain, 19 days quiet)",why:["Connection is set to Maintain; the nudge threshold is 14 days","Family is one of your three North Star values"],exp:"One short call, placed after dinner when you're usually free"},
    {d:"Nov 5",attr:"WLT",what:"Added a database quest to the week",chg:"PostgreSQL Indexing: 0 → 2 sessions a week",why:["Oct 30 mock interview scored indexing 2/5","Only one database session in 14 days"],exp:"Close the gap before your next mock on Nov 20"},
    {d:"Oct 31",attr:"CHR",what:"Dropped bonus quests for 3 days",chg:"Bonus quests: 2 → 0",why:["You reported low energy three evenings in a row","Core clears fell to 1 of 2"],exp:"Protect sleep and continuity. Bonus quests returned on Nov 3"},
    {d:"Oct 27",attr:"WLT",what:"Held DP difficulty, added prerequisite review",chg:"DP: medium → easy + recursion review",why:["1 of 4 DP attempts independent"],exp:"Build the base before raising difficulty again"}
  ],
  week:{label:"Week 7 · 2–8 Nov",core:"15 of 18",bonus:"5 of 9",evidence:32,
    advanced:[["Wealth","API Design","Practicing → Capable"],["Wealth","Production Debugging","Practicing → Capable"],["Character","Discipline","Practicing → Capable"]],
    easier:"Sliding-window problems: median 31 → 22 minutes",harder:"Dynamic programming: 1 of 4 independent",avoided:"System design: 1 of 3 planned sessions done",
    pattern:"You clear 92% of quests started before 9 pm and 48% of those started after. Design quests slipped every time they were scheduled last.",
    balance:"Wealth produced 53% of this week's evidence, which matches its Focus setting. Connection produced none; it's set to Maintain, so the System has suggested one short quest.",
    next:["Design sessions move to the start of your evening block","DP gets two short recursion drills before any new DP problem","One Connection quest is offered after dinner on Wednesday"],
    solveRate:[38,44,47,52,58,63,71], solveTarget:80},
  levelHistory:[1,4,7,10,13,15,17,19,20,21]
};

/* Today's candidates (Day 47). slot = life quest hosted in protected time, outside the focus budget. */
const CANDIDATES = [
  {id:"q-graph",kind:"core",title:"Graph Gate",sub:"Solve 2 unseen medium graph problems without hints",subLow:"Solve 1 unseen medium graph problem without hints",
   attr:"WLT",skill:"earning",spec:"graphs",path:"Earning Power › Graphs",diff:"Medium+",min:60,minLow:30,score:.92,format:"Practice",value:"Freedom",
   why:"4 of your last 5 graph solves were independent. Two more clean solves reach Capable and unseal the Trial of Graphs.",
   clear:["Solve both problems without opening hints or solutions","Write your approach in 2 lines before coding","Note the time each took"],
   problems:["Course Schedule (cycle detection)","Redundant Connection (union-find)"],xp:140},
  {id:"q-index",kind:"core",title:"Index Autopsy",sub:"Find out why Postgres ignores an index on a 2M-row table",subLow:"Read one EXPLAIN plan and name why the index was skipped",
   attr:"WLT",skill:"earning",spec:"pgindex",path:"Earning Power › PostgreSQL Indexing",diff:"Intermediate",min:35,minLow:15,score:.81,format:"Debug a simulated failure",value:"Freedom",
   why:"Your Oct 30 mock interview scored indexing 2 of 5, and you've had one database session since. Your next mock is on Nov 20.",
   clear:["Run EXPLAIN ANALYZE on the slow query","Name the reason the planner skipped the index","Write the fix and its trade-off in 3 sentences"],xp:90},
  {id:"q-run",kind:"core",slot:"Gym · 19:30",title:"Tempo Run",sub:"25 minutes: 5 easy, 15 at 5:25/km, 5 easy",subLow:"20 minutes easy, no pace target",
   attr:"HLT",skill:"endurance",spec:"fivek",path:"Endurance › 5K pace",diff:"Tempo",min:25,minLow:20,score:.7,format:"Train",value:"Craft",
   why:"Tempo sessions move your 5K pace fastest. It sits inside your protected gym hour, so it takes nothing from your focus time.",
   clear:["Hold 5:25/km or faster for the middle 15 minutes","Log average pace"],xp:60},
  {id:"q-echo",kind:"side",title:"Whiteboard Echo",sub:"Explain consistent hashing out loud in 5 minutes, then write down the gaps",
   attr:"WIS",skill:"communication",spec:"tradeoffs",path:"Communication › Explaining trade-offs",diff:"Short",min:15,score:.55,format:"Explain",value:"Craft",
   why:"Optional. Speaking a concept out loud exposes gaps reading hides. Evidence goes to Wisdom · Communication, not to Earning Power.",clear:["Time yourself for 5 minutes","List 2 things you couldn't explain cleanly"],xp:40},
  {id:"q-chal",kind:"challenge",title:"Alien Dictionary",sub:"A hard topological-sort problem, no time limit",attr:"WLT",skill:"earning",spec:"graphs",path:"Earning Power › Graphs",diff:"Hard",min:45,score:.6,format:"Challenge",value:"Freedom",
   why:"Offered because your medium graph solves are now consistent. Hard problems test whether the pattern transfers.",clear:["Attempt for up to 45 minutes","Hints are allowed; record when you used one"],xp:180},
  {id:"q-draw",kind:"explore",title:"Draw the Machine",sub:"Sketch by hand how a B-tree index finds one row. Don't look it up first.",attr:"WIS",skill:"creativity",path:"Creativity",diff:"Exploration",min:20,score:.5,format:"Explore",value:"Craft",
   why:"Something different. Drawing a mechanism from memory shows what you really understand, and it uses Creativity, your least-used Wisdom skill.",clear:["Draw first, check after","Circle the part you got wrong"],xp:50,sealed:true},
  {id:"q-call",kind:"side",slot:"After dinner · 21:00",title:"Call Home",sub:"Ten minutes with your parents. No agenda.",attr:"CON",skill:"family",path:"Family",diff:"Light",min:10,score:.5,format:"Connect",value:"Family",offerOnly:true,
   why:"Connection has been quiet for 19 days and Family is one of your North Star values. Short and optional.",clear:["Call","Afterwards, note one thing you learned about their week"],xp:30}
];
const MIN_CLEAR = [
  {id:"m1",title:"One graph problem",sub:"Re-solve a medium you've seen before, from memory",attr:"WLT",min:20},
  {id:"m2",title:"A ten-minute walk",sub:"No phone. Counts toward Health · Recovery",attr:"HLT",min:10},
  {id:"m3",title:"One concept review",sub:"Read your notes on composite indexes and explain them in 3 lines",attr:"WLT",min:10}
];
const PROTECTED = [{label:"Work",time:"10:00–19:00"},{label:"Gym",time:"19:30–20:30",note:"Can host Health quests"},{label:"Dinner",time:"20:45–21:30",note:"Can host Connection quests"},{label:"Sleep",time:"23:30–07:00",note:"Never touched"}];
const VALUES = ["Craft","Freedom","Family","Health","Growth","Security","Adventure","Service","Creativity","Integrity","Faith","Community"];

/* Onboarding interpretation templates */
const TEMPLATES = {
  eng:{match:/engineer|interview|backend|developer|swe|job|role|platform|software|lpa|₹|coding|salary|career/i,attr:"WLT",skill:"Earning Power",also:"Wisdom · Communication",
    title:"Become interview-ready for ₹40L+ backend and platform roles",outcome:"Offers from strong product companies for backend or platform roles",
    criteria:["Solve unseen medium DSA problems independently in under 30 minutes","Design common systems and defend the trade-offs","Explain database and backend fundamentals with confidence","Score 4/5 or better in three mock interviews","Keep an active pipeline of 3+ interview processes"],
    specs:["Graphs","Dynamic Programming","System Design","PostgreSQL","Interviewing"],chapters:["Foundations","Pattern mastery","Design fluency","Interview gauntlet","The offer"]},
  fit:{match:/run|marathon|5k|10k|gym|fit|weight|strength|health|sleep/i,attr:"HLT",skill:"Endurance",also:"Character · Discipline",
    title:"Run a half marathon in under 2 hours",outcome:"Finish a half marathon at 5:40/km or faster, injury-free",
    criteria:["Run 4 times a week for 8 consecutive weeks","Complete a 16 km long run comfortably","Hold 5:40/km for 10 km","Finish the race under 2:00:00"],
    specs:["Aerobic base","Long runs","Speed work"],chapters:["Base building","Long runs","Speed work","Taper and race"]},
  con:{match:/family|friend|partner|parents|kids|relationship|people/i,attr:"CON",skill:"Family",also:"Character · Emotional Regulation",
    title:"Be present for the people closest to me",outcome:"Regular, undistracted time with family and close friends",
    criteria:["A real conversation with family every week","One plan with a close friend each month","Phone-free dinners 5 nights a week"],specs:["Weekly call","Phone-free time"],chapters:["Rhythm","Depth"]},
  ctr:{match:/build|ship|write|mentor|teach|volunteer|startup|open source|create/i,attr:"CTR",skill:"Creation",also:"Wisdom · Creativity",
    title:"Ship something useful that other people rely on",outcome:"A project with real users",
    criteria:["A working first version in public","10 people use it in a week","A written post-mortem of what you learned"],specs:["Shipping","Feedback loops"],chapters:["Prototype","First users","Iterate"]},
  wis:{match:/read|learn|book|study|think|language/i,attr:"WIS",skill:"Knowledge",also:"Character · Discipline",
    title:"Read and apply one serious book every month",outcome:"Twelve books read, each with notes and one applied idea",
    criteria:["Finish one book a month","Write a one-page summary for each","Apply one idea and record the result"],specs:["Reading","Note-taking"],chapters:["Habit","Synthesis"]}
};
