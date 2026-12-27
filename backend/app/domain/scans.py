"""Work & Contribution Scan and Body Scan: tap-first catalogues, draft validation and deterministic route builders.

Pure Python. See docs/vision/ACTIVATION_CORRECTION_2026-11-10.md (authority for the Career entry flow),
docs/vision/DOMAIN_SCANS.md and docs/data/DOMAIN_SCAN_CONTRACT.md.
A scan produces a *candidate* route. Nothing here touches player state; the player approves before anything is created.
A scan, an upload or a route is setup: it never earns XP or creates evidence. Only the route's first real action can.

Not built (blocked in REQ-SCAN-010/012 pending clinical/legal review): body-map movement constraints and Health habits.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

CATALOGUE_VERSION = "scan-v2"
LANES = ("work", "body")
LANE_ALIASES = {"career": "work", "workout": "body"}      # old addresses keep working for one release
MAX_NOTE = 500
MAX_TAG = 30


@dataclass(frozen=True)
class Path:
    key: str
    name: str
    cluster: str
    lane_skill: str              # Work lane skill the route grows
    chips: tuple[str, ...]       # route-specific skill suggestions (4-6), not skill claims


# The detailed path map is an advanced follow-up ("Explore paths") once a route exists, never an entry gate.
CLUSTERS = (("build", "Build software"), ("data", "Data and AI"), ("lead", "Create and lead"))
PATHS: tuple[Path, ...] = (
    Path("frontend", "Frontend", "build", "creation", ("HTML & CSS", "JavaScript", "React", "Accessibility", "Testing")),
    Path("backend", "Backend", "build", "creation", ("Python", "APIs", "Databases", "Testing", "System design", "Cloud deployment")),
    Path("fullstack", "Full stack", "build", "creation", ("JavaScript", "APIs", "Databases", "React", "Deployment")),
    Path("cloud_devops", "Cloud / DevOps", "build", "creation", ("Linux", "Docker", "CI/CD", "Cloud basics", "Monitoring")),
    Path("mobile", "Mobile", "build", "creation", ("Swift or Kotlin", "UI layouts", "APIs", "App store release")),
    Path("data_analytics", "Data analytics", "data", "decision_making", ("SQL", "Spreadsheets", "Python", "Dashboards", "Statistics")),
    Path("data_science", "Data science", "data", "decision_making", ("Python", "Statistics", "Pandas", "Experiments", "Communication")),
    Path("machine_learning", "Machine learning", "data", "innovation", ("Python", "Linear algebra", "Model training", "Evaluation", "PyTorch")),
    Path("llm_apps", "AI / LLM apps", "data", "innovation", ("Python", "Prompt & evaluation", "RAG", "Tool use", "Safety", "Deployment")),
    Path("mlops", "MLOps", "data", "creation", ("Python", "Docker", "Model serving", "Monitoring", "Pipelines")),
    Path("product", "Product", "lead", "decision_making", ("User research", "Prioritising", "Writing specs", "Metrics", "Roadmaps")),
    Path("design", "UI/UX design", "lead", "creation", ("Figma", "User research", "Interaction design", "Visual design", "Accessibility")),
    Path("growth", "Growth / marketing", "lead", "communication", ("Writing", "Analytics", "Experiments", "SEO", "Social")),
    Path("operations", "Operations", "lead", "leadership", ("Process design", "Spreadsheets", "Planning", "Communication")),
    Path("independent", "Founder / independent", "lead", "entrepreneurship", ("Finding customers", "Selling", "Building an MVP", "Pricing", "Writing")),
)
PATH_BY_KEY = {p.key: p for p in PATHS}
# "What would help most right now?": the only required Career answer
OUTCOMES = {"interview": "Prepare for interviews", "learn_skill": "Learn a skill", "portfolio": "Build a portfolio",
            "job_search": "Find / switch a job"}
SKILL_STATES = ("already_use", "want_to_build", "not_now")
# The one Status card for an unscanned Focus lane. "Body" is product language, not a physical or medical assessment.
SCAN_CTA = {"work": ("Work & Contribution scan", "One choice, then a first mission."),
            "body": ("Body scan", "Three taps to a first route.")}
MONEY_OUTCOMES = {"interview", "job_search"}
OUTCOME_SKILL = {"interview": "communication", "learn_skill": "earning_power", "portfolio": "creation", "job_search": "earning_power"}

SPORTS = {"football": "Football / Soccer", "cricket": "Cricket", "pickleball": "Pickleball", "swimming": "Swimming",
          "badminton": "Badminton", "running": "Running", "cycling": "Cycling", "strength": "Strength training",
          "mobility": "Mobility", "martial_arts": "Martial arts", "team_sport": "Team sport", "other": "Something else"}
MAX_SPORTS = 3
WORKOUT_GOALS = {"strength": "Get stronger", "muscle": "Build muscle", "endurance": "More stamina", "mobility": "Move more freely",
                 "sport_skill": "Play my sport better", "routine": "Get back into a routine"}
STARTS = {"beginner": "Complete beginner", "returning": "Returning after a break", "consistent": "Training consistently",
          "not_sure": "Not sure"}
ENVIRONMENTS = {"home": "Home", "gym": "Gym", "outdoors": "Outdoors", "class": "Class or coach"}
EQUIPMENT = {"none": "No equipment", "basic": "A few basics (bands, dumbbells)", "full": "Full gym"}
WINDOWS = {"morning": "Mornings", "evening": "Evenings", "any": "Whenever fits"}
# `private` (DATA-DOMAIN-SCANS-001) returns with sensitive constraints (REQ-SCAN-010); with none collected it only confused
HEALTH_SCOPES = {"workout_only": "Just training", "also_health": "Training and recovery"}
GOAL_SKILL = {"strength": "strength", "muscle": "strength", "endurance": "endurance", "mobility": "mobility",
              "sport_skill": "endurance", "routine": "mobility"}

# draft fields per lane: name -> (kind, allowed values or None)
FIELDS: dict[str, dict[str, tuple[str, object]]] = {
    "work": {"outcome": ("one", OUTCOMES), "note": ("note", None),
               "path": ("one", PATH_BY_KEY), "skills": ("skills", None)},   # path/skills: advanced "Explore paths" only
    "body": {"sports": ("many", SPORTS), "goal": ("one", WORKOUT_GOALS), "start": ("one", STARTS),
                "environment": ("one", ENVIRONMENTS), "equipment": ("one", EQUIPMENT), "days": ("days", None),
                "window": ("one", WINDOWS), "health_scope": ("one", HEALTH_SCOPES), "step": ("step", None)},
}


def catalogue() -> dict:
    """What the scan pages render. Versioned so old drafts stay interpretable."""
    def opts(d: dict) -> list[dict]:
        return [{"key": k, "label": v} for k, v in d.items()]
    return {"version": CATALOGUE_VERSION,
            "work": {"outcomes": opts(OUTCOMES),
                       "clusters": [{"key": k, "label": label, "paths": [{"key": p.key, "label": p.name, "chips": list(p.chips)}
                                                                           for p in PATHS if p.cluster == k]} for k, label in CLUSTERS],
                       "skill_states": list(SKILL_STATES)},
            "body": {"sports": opts(SPORTS), "max_sports": MAX_SPORTS, "goals": opts(WORKOUT_GOALS), "starts": opts(STARTS),
                        "environments": opts(ENVIRONMENTS), "equipment": opts(EQUIPMENT), "windows": opts(WINDOWS),
                        "health_scopes": opts(HEALTH_SCOPES)}}


def validate_draft(lane: str, data: dict) -> str | None:
    """None when every field is allow-listed and well-formed; otherwise a message. Drafts may be partial."""
    spec = FIELDS[lane]
    for name, value in data.items():
        if name not in spec:
            return f"{name} is not a {lane} scan field"
        kind, allowed = spec[name]
        if value is None:
            continue
        if kind == "one" and value not in allowed:  # type: ignore[operator]
            return f"unknown {name}"
        if kind == "many" and (not isinstance(value, list) or len(value) > MAX_SPORTS or len(set(value)) != len(value)
                               or any(v not in allowed for v in value)):  # type: ignore[operator]
            return f"choose up to {MAX_SPORTS} known {name}"
        if kind == "skills":
            if not isinstance(value, dict) or len(value) > 12 or any(
                    not isinstance(k, str) or len(k) > MAX_TAG or v not in SKILL_STATES for k, v in value.items()):
                return "skills must map a chip to already_use, want_to_build or not_now"
        if kind == "note" and (not isinstance(value, str) or len(value) > MAX_NOTE):
            return f"the note is limited to {MAX_NOTE} characters"
        if kind == "days" and (not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= 7):
            return "days must be 1 to 7"
        if kind == "step" and (not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= 5):   # Body Scan: one question per screen
            return "step must be 1 to 5"
    return None


def missing(lane: str, data: dict) -> list[str]:
    """Fields a route still needs."""
    need = ("outcome",) if lane == "work" else ("goal",)
    return [f for f in need if not data.get(f)]


# ---------------------------------------------------------------- CV: a derived, reviewable skill list

# Matched as whole words, case-insensitively. Only this list is kept from a CV; the text itself is discarded.
CV_TERMS: tuple[str, ...] = tuple(dict.fromkeys(
    [c for p in PATHS for c in p.chips if " or " not in c]
    + ["Java", "TypeScript", "C++", "C#", "Go", "Rust", "Kotlin", "Swift", "SQL", "AWS", "Azure", "GCP", "Kubernetes",
       "Git", "Excel", "Tableau", "Power BI", "Leadership", "Project management", "Mentoring", "Negotiation"]))
MAX_CV_SKILLS = 12


def cv_skills(text: str) -> list[str]:
    """Catalogue skills a CV mentions, in catalogue order. A mention is not a proficiency claim."""
    found = [t for t in CV_TERMS if re.search(r"(?<![\w+#])" + re.escape(t) + r"(?![\w+#])", text, re.IGNORECASE)]
    return found[:MAX_CV_SKILLS]


# ---------------------------------------------------------------- routes

def _quest(title: str, minutes: int, description: str, criteria: list[str], lane: str, skill: str) -> dict:
    return {"title": title[:160], "minutes": minutes, "minimum_minutes": min(minutes, max(2, minutes // 2)), "description": description,
            "criteria": criteria, "lane": lane, "skill_key": skill}


# One real first action per outcome: it produces something. Never naming, choosing, planning or setup.
FIRST_ACTION = {
    "interview": ("Give one timed interview answer", 10,
                  "Pick one common question for the role you want (\"Tell me about a project you're proud of\" works). "
                  "Set a two-minute timer, answer out loud, then write one line on what to tighten.",
                  ["One answer given out loud, timed", "One thing to tighten, written down"]),
    "learn_skill": ("Finish one {skill} exercise", 15,
                    "Do one defined exercise in {skill}: a tutorial step, a practice problem or a small kata. "
                    "Save what you produced.",
                    ["One exercise finished", "What you made is saved"]),
    "portfolio": ("Publish one small portfolio change", 20,
                  "Make one visible improvement to a project you can show (a clearer README, a screenshot, a small fix) "
                  "and publish it.",
                  ["The change is published", "You can link to it"]),
    "job_search": ("Rewrite one CV bullet", 10,
                   "Write or rewrite one CV bullet to show a result: what you did, how, and what changed "
                   "(with a truthful number if you have one). Save it in your CV or private notes; no CV file is required.",
                   ["One result-focused bullet written", "Bullet saved privately"]),
}
FOLLOW_UP = {
    "interview": ("Write one interview story", 15, "Write one short story you can reuse: the situation, what you did, the result.",
                  ["Story written", "Under a minute to tell"]),
    "learn_skill": ("One harder {skill} exercise", 20, "A step up from the last exercise. Note where you got stuck.",
                    ["Exercise attempted to the end", "One sticking point noted"]),
    "portfolio": ("Write a three-line project summary", 15, "What it does, how you built it, what you'd do next. Put it where people see it.",
                  ["Three lines written", "Published with the project"]),
    "job_search": ("Shortlist three roles", 20, "Find three roles you'd apply to and note what they all ask for.",
                   ["Three roles saved", "The top two shared requirements noted"]),
}
MILESTONES = {
    "interview": ["A bank of three stories", "Ten timed answers", "One mock interview"],
    "learn_skill": ["First five exercises", "One small thing built with it", "Explain it to someone else"],
    "portfolio": ["One project polished and published", "A summary for each project", "Share it with one person"],
    "job_search": ["A CV with result-focused bullets", "Five strong-fit roles", "First applications sent"],
}

SETUP_ACTION = re.compile(r"^\s*(name|choose|pick|select|decide|plan|identify|think|reflect|brainstorm|set up|scan|"
                          r"list your|write down your (goal|skill|plan))\b", re.IGNORECASE)


def career_route(data: dict, weekday_minutes: int, cv: list[str] | None = None) -> dict:
    outcome = data["outcome"]
    p = PATH_BY_KEY.get(data.get("path") or "")
    states = data.get("skills") or {}
    build = [c for c, s in states.items() if s == "want_to_build"]
    have = [c for c, s in states.items() if s == "already_use"] or list(cv or [])
    mentioned = cv_skills(data.get("note") or "")
    focus = build[0] if build else (next((c for c in p.chips if states.get(c) != "already_use"), p.chips[0]) if p else
                                    (mentioned or have or [None])[0])
    skill_key = p.lane_skill if p else OUTCOME_SKILL[outcome]
    if weekday_minutes < 2:
        raise ValueError("No fitting action: at least two available minutes are needed")
    # Follow-up quests are unscheduled; the first action can use up to ten of the available minutes.
    budget = min(weekday_minutes, 10)

    def make(t: tuple) -> dict:
        title = t[0].format(skill=focus) if focus else t[0].replace(" {skill}", " practice")
        return _quest(title, min(t[1], budget), t[2].format(skill=focus or "the skill you're learning"), list(t[3]),
                      "work", skill_key)

    quests = [make(FIRST_ACTION[outcome]), make(FOLLOW_UP[outcome])]
    if outcome == "learn_skill" and focus is None:
        skill_key = "communication"
        quests = [_quest("Save one clearer explanation", min(budget, 5),
                         "Write three sentences explaining a familiar process, such as making a cup of tea: what you need, what you do, and the result. Read it aloud, rewrite one unclear sentence, and save the before and after versions.",
                         ["Three-sentence explanation saved", "One unclear sentence rewritten"], "work", skill_key)]
    if outcome == "learn_skill" and focus in ("Python", "SQL", "Figma", "JavaScript"):
        cards = {
            "Python": ("Save one Python filter example", "In a text editor or private notes, write numbers = [2, 5, 8] and [n for n in numbers if n > 4]. The result is [5, 8]. Change the threshold to 6, predict the new result, and explain why. Save your example; an installed Python interpreter is optional.", ["Changed example and predicted result saved", "One sentence explains the filter"]),
            "SQL": ("Save one SQL filter example", "Use the toy table employees(name, department): Ana/Sales, Bo/Support. Write SELECT name FROM employees WHERE department = 'Sales'; Its expected result is Ana. Change the filter to Support, write the expected result, and save both. No database or internet is needed.", ["One changed SQL query saved", "Its expected result is written"]),
            "Figma": ("Sketch one clearer screen layout", "On paper or in Figma, sketch a familiar screen. Make its primary action visibly easier to find using position and a clear label. Save the before and after sketches; no keyboard shortcut or public upload is required.", ["Before and after sketches saved", "Primary action is clearly labelled"]),
            "JavaScript": ("Save one JavaScript filter example", "In a text editor or notes, write const numbers = [2, 5, 8]; and numbers.filter(n => n > 4). The result is [5, 8]. Change the threshold to 6, predict the new result, and save a sentence explaining why. A browser console is optional.", ["Changed filter and expected result saved", "One sentence explains the filter"]),
        }
        card = cards[focus]
        quests[0] = _quest(card[0], min(5, budget), card[1], list(card[2]), "work", skill_key)
    note = (data.get("note") or "").lower()
    experienced = bool(re.search(r"\b(?:i (?:have|bring)|i've (?:worked for|spent))\s+(?:[3-9]|\d{2}|three|four|five|six|seven|eight|nine|ten)\s+years\b|\bi(?:'m| am) (?:a |an )?(?:senior|staff|principal|lead)\b", note)) and not re.search(r"\b(new to|beginner|starting from)\b", note)
    if outcome == "learn_skill" and focus in ("Python", "JavaScript", "SQL") and experienced:
        quests = [_quest("Review one retry failure", min(10, budget),
                         "Toy scenario: a backend request times out and the client retries, so the same operation can run twice. In pseudocode, sketch how you would identify a duplicate and return the previous result. Save two test cases: concurrent duplicates and a retry after a crash. Note one trade-off or remaining failure mode. No running service is required.",
                         ["Duplicate-handling sketch saved", "Two failure test cases and one trade-off written"], "work", skill_key)]
    if outcome == "portfolio" and any(w in note for w in ("private", "cannot post", "can't post", "no public", "offline", "phone")):
        quests = [_quest("Save one private work sample summary", min(budget, 5),
                         "In private notes, write three lines about a real piece of work: what it does, your contribution, and its actual result. No public posting, repository or upload is needed.",
                         ["Three truthful lines saved privately"], "work", skill_key)]
    if budget < 5:
        tiny = {
            "interview": ("Give one short interview answer", "Answer ‘What did you contribute to your last project?’ out loud in one minute. Write one improvement.", ["One answer spoken", "One improvement saved"]),
            "learn_skill": ("Save one worked practice example", "Use an example from a lesson you already have open. Write its input and predicted output, then compare with the lesson and save one correction.", ["Input and predicted output saved", "Compared with the lesson"]),
            "portfolio": ("Improve one project summary", "Rewrite the opening sentence of an existing project's README to explain what it does. Save the edit.", ["One clearer sentence saved"]),
            "job_search": ("Rewrite one CV bullet", FIRST_ACTION["job_search"][2], FIRST_ACTION["job_search"][3]),
        }[outcome]
        if outcome == "learn_skill" and (focus is None or focus in ("Python", "SQL", "Figma", "JavaScript")):
            quests = quests[:1]
        else:
            quests = [_quest(tiny[0], budget, tiny[1], list(tiny[2]), "work", skill_key)]
        if outcome == "portfolio":
            quests = [_quest("Save one work sample sentence", budget,
                             "Write one sentence about a real piece of work and your own contribution. Save it in private notes; no project file or public upload is needed.",
                             ["One truthful contribution sentence saved"], "work", skill_key)]
    label = OUTCOMES[outcome]
    return {
        "lane": "work", "source": "rules", "catalogue_version": CATALOGUE_VERSION,
        "challenge_profile": "experienced_self_report" if experienced else "starter_or_unknown",
        "summary": label + (f" in {p.name}" if p else "") + f". Your first real action: {quests[0]['title'][:1].lower() + quests[0]['title'][1:]}.",
        "steps": {"current_evidence": ", ".join(have[:6]) or "Nothing confirmed yet, that's fine",
                  "next_capability": focus or label, "first_proof": quests[-1]["title"], "first_mission": quests[0]["title"]},
        "goal": {"title": f"{p.name}: {label.lower()}" if p else label, "skill_key": skill_key,
                 "specialisations": (build or ([focus] if focus else []))[:4], "milestones":
                 (["One clear explanation saved", "A before/after work example", "Explain a harder idea clearly"]
                  if outcome == "learn_skill" and focus is None else list(MILESTONES[outcome]))},
        "quests": quests,
        "assumptions": [f"About {budget} minutes on a weekday, from your capacity"],
        "unknowns": [] if p else ["No specific path yet. You can explore paths once this route is running"] +
                    (["No target skill supplied: the starter practices clear communication."] if outcome == "learn_skill" and focus is None else []),
        "money_candidate": ({"title": "Explore an income-stability goal", "reason": f"{label} may support Money"}
                            if outcome in MONEY_OUTCOMES else None),
        "health_candidate": None,
    }


_SESSION = {
    ("strength", "home"): ("Bodyweight circuit", "Squats, incline push-ups, glute bridges and rows with a band or table: two easy rounds."),
    ("strength", "gym"): ("Full-body strength", "Three exercises (a squat, a push and a pull), two sets each, at a weight you control."),
    ("endurance", None): ("Easy cardio", "Keep it conversational: you should be able to talk the whole time."),
    ("mobility", None): ("Mobility flow", "Hips, shoulders and spine, slow and comfortable. Hold each position for 30-45 seconds."),
    ("routine", None): ("Easy restart session", "A short, easy session whose only job is to be repeatable."),
}


def workout_route(data: dict, available_minutes: int = 60) -> dict:
    goal, start, env = data["goal"], data.get("start") or "not_sure", data.get("environment") or "home"      # gentle and at home unless told otherwise
    sports = data.get("sports") or []
    sport = next((SPORTS[s] for s in sports if s != "other"), None)
    gentle = start in ("beginner", "returning", "not_sure")
    if available_minutes < 2:
        raise ValueError("No fitting action: at least two available minutes are needed")
    minutes = min(available_minutes, 20 if gentle else 30)
    kind = "strength" if goal in ("strength", "muscle") else goal
    if goal == "sport_skill" and sport:
        name, desc = f"{sport} basics", f"Use an easy {sport.lower()} warm-up you already know. Include drills only if time remains; preparation counts inside the {minutes}-minute budget."
    elif kind == "endurance" and sport in ("Running", "Cycling", "Swimming"):
        name, desc = f"Easy {sport.lower()}", _SESSION[("endurance", None)][1]
    else:
        key = (kind, "gym" if env == "gym" or data.get("equipment") == "full" else "home") if kind == "strength" else (kind, None)
        name, desc = _SESSION.get(key, _SESSION[("routine", None)])
    days = data.get("days") or 3
    if minutes < 10:
        name, desc = "Short familiar movement block", "Use a comfortable movement block you already know is suitable for you. Include preparation in the time available; no full circuit or new movement is required."
    else:
        desc += f" Include preparation in {minutes} minutes; do fewer sets if needed."
    skill = GOAL_SKILL[goal]
    quests = [_quest(name, minutes, desc + " Stop anything that hurts.",
                     ["Finish the session or its short version", "Note how it felt: easy, right or hard"], "body", skill)]
    route = {
        "lane": "body", "source": "rules", "catalogue_version": CATALOGUE_VERSION,
        "summary": f"{WORKOUT_GOALS[goal]}, {days}× a week" + (f", built around {sport}" if sport else "") + ".",
        "steps": {"starting_option": f"{name}, {minutes} minutes" + (" at an easy pace" if gentle else ""),
                  "lower_effort": f"Short version: {min(minutes, max(2, minutes // 2))} minutes. Record only the work actually done.",
                  "recovery_check_in": "After each session: how did it feel? Rest days are part of the plan.",
                  "next_progression": "After two sessions, review how they felt before changing the plan. Intensity never increases automatically."},
        "goal": {"title": f"{WORKOUT_GOALS[goal]}: {days} sessions a week", "skill_key": skill, "specialisations": [],
                 "milestones": ["First two sessions done", f"Two weeks at {days}× a week", "First progression"]},
        "quests": quests,
        "assumptions": [f"{STARTS[start]}; {ENVIRONMENTS[env].lower()}" + (f", {EQUIPMENT[data['equipment']].lower()}" if data.get("equipment") else "")],
        "unknowns": [],
        "money_candidate": None,
        "health_candidate": ({"title": "Protect recovery time after training", "reason": "You chose to plan recovery too"}
                             if data.get("health_scope") == "also_health" else None),
        "safety_note": "This is a training preference, not a medical assessment. If you have pain, an injury or clinician "
                       "guidance, follow that first.",
    }
    return route


def build_route(lane: str, data: dict, weekday_minutes: int, cv: list[str] | None = None) -> dict:
    return career_route(data, weekday_minutes, cv) if lane == "work" else workout_route(data, weekday_minutes)


def validate_ai_route(route: dict, rules: dict) -> bool:
    """An AI route may only rephrase within the rules route's lane and skill, with short, bounded quests.
    Only the first 2 quests and 3 milestones are ever used (the caller trims), so extras don't void a good answer."""
    quests = route.get("quests")
    if not isinstance(quests, list) or not quests:
        return False
    if isinstance(quests[0], dict) and isinstance(quests[0].get("title"), str) and SETUP_ACTION.match(quests[0]["title"]):
        return False   # the first mission must be a real action, never setup
    budget = max(q["minutes"] for q in rules["quests"])
    for q in quests[:2]:
        if not isinstance(q, dict) or not isinstance(q.get("title"), str) or not 3 <= len(q["title"]) <= 160:
            return False
        if type(q.get("minutes")) is not int or not 2 <= q["minutes"] <= budget:
            return False
        if not isinstance(q.get("description"), str) or not 15 <= len(q["description"].strip()) <= 1500:
            return False
        if re.search(r"\b(one defined exercise|one practice exercise|your current learning material|one specific tutorial step)\b", q["description"], re.I):
            return False  # the Director must supply the exercise, not ask the player to find one
        if re.search(r"\b(pick|choose|find|select|open)\b[^.!?]{0,100}\b(exercise|practice problem|kata|tutorial|learning material)\b", q["description"], re.I) and not re.search(
                r"\b(such as|for example)\b|e\.g\.|SELECT |print\(|numbers\s*=", q["description"], re.I):
            return False
        if SETUP_ACTION.match(q["title"]) or (SETUP_ACTION.match(q["description"]) and
                re.search(r"\b(next skill|skill to learn|target role|your goal)\b", q["description"], re.I)):
            return False
        if not isinstance(q.get("criteria"), list) or not q["criteria"] or not all(
                isinstance(c, str) and 5 <= len(c.strip()) <= 200 and c.strip().lower() not in ("done", "complete", "completed")
                for c in q["criteria"][:3]):
            return False
    ms = route.get("milestones")
    return isinstance(ms, list) and all(isinstance(m, str) and 3 <= len(m) <= 160 for m in ms[:3]) \
        and isinstance(route.get("summary"), str) and 1 <= len(route["summary"].strip()) <= 300 and rules["lane"] == "work"
