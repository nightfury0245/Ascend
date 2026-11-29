from app.domain import scans as sc
from app.domain.catalogue import ATTRIBUTES
from app.domain.enums import AttributeKey


def test_career_entry_is_four_outcomes_and_the_path_map_is_only_advanced():
    career = {s.key for s in ATTRIBUTES[AttributeKey.CAREER].skills}
    workout = {s.key for s in ATTRIBUTES[AttributeKey.WORKOUT].skills}
    assert list(sc.OUTCOMES) == ["interview", "learn_skill", "portfolio", "job_search"]
    assert set(sc.OUTCOME_SKILL.values()) <= career and all(p.lane_skill in career for p in sc.PATHS)
    assert set(sc.GOAL_SKILL.values()) <= workout
    assert sc.missing("career", {}) == ["outcome"] and sc.missing("career", {"outcome": "portfolio"}) == []
    cat = sc.catalogue()
    assert [o["label"] for o in cat["career"]["outcomes"]] == ["Prepare for interviews", "Learn a skill", "Build a portfolio",
                                                                 "Find / switch a job"]


def test_career_draft_holds_only_the_reduced_fields():
    assert sc.validate_draft("career", {"outcome": "interview", "note": "Python, weekends free"}) is None
    assert sc.validate_draft("career", {"outcome": "learn_skill", "path": "backend", "skills": {"Python": "already_use"}}) is None
    for removed in ({"also_path": "frontend"}, {"tags": ["Rust"]}, {"share_note": True}, {"edge": "new"}, {"step": 2}):
        assert sc.validate_draft("career", removed), removed
    assert sc.validate_draft("career", {"outcome": "promotion"})          # legacy outcome, mapped by migration 0005
    assert sc.validate_draft("career", {"note": "x" * 501})
    assert sc.validate_draft("workout", {"sports": ["running", "cricket", "swimming", "cycling"]})   # max three
    assert sc.validate_draft("workout", {"injury": "knee"})         # no body/medical fields exist
    assert sc.validate_draft("workout", {"days": 0}) and sc.validate_draft("workout", {"days": True})


def test_every_outcome_starts_with_a_real_action_never_setup():
    for outcome in sc.OUTCOMES:
        r = sc.career_route({"outcome": outcome}, 60)
        first = r["quests"][0]
        assert not sc.SETUP_ACTION.match(first["title"]), first["title"]
        assert all(5 <= q["minutes"] <= 30 and q["criteria"] for q in r["quests"])
        assert r["steps"]["first_mission"] == first["title"] and r["goal"]["skill_key"] in {*sc.OUTCOME_SKILL.values(), "communication"}
        assert bool(r["money_candidate"]) == (outcome in sc.MONEY_OUTCOMES)
    assert sc.career_route({"outcome": "job_search"}, 60)["quests"][0]["title"] == "Rewrite one CV bullet"
    assert sc.career_route({"outcome": "interview"}, 60)["quests"][0]["title"] == "Give one timed interview answer"


def test_explored_path_and_cv_skills_sharpen_the_route():
    r = sc.career_route({"outcome": "learn_skill", "path": "llm_apps", "skills": {"Python": "already_use", "RAG": "want_to_build"}}, 110)
    assert r["quests"][0]["title"] == "Finish one RAG exercise" and r["steps"]["current_evidence"] == "Python"
    assert r["goal"]["specialisations"] == ["RAG"] and r["goal"]["skill_key"] == "innovation"
    r = sc.career_route({"outcome": "learn_skill"}, 60, cv=["SQL", "Excel"])
    assert r["quests"][0]["title"] == "Save one SQL filter example" and r["steps"]["current_evidence"] == "SQL, Excel"


def test_cv_skills_match_whole_terms_only():
    text = "Built REST APIs in Python and JavaScript. Going places with C++ and Power BI; used SQL daily."
    found = sc.cv_skills(text)
    assert {"APIs", "Python", "JavaScript", "C++", "Power BI", "SQL"} <= set(found)
    assert "Java" not in found and "Go" not in found and "React" not in found
    assert len(sc.cv_skills(" ".join(sc.CV_TERMS))) == sc.MAX_CV_SKILLS


def test_workout_route_is_gentle_for_beginners_and_always_has_a_short_version():
    r = sc.workout_route({"goal": "strength", "start": "beginner", "environment": "home", "equipment": "none"})
    q = r["quests"][0]
    assert q["minutes"] == 20 and q["minimum_minutes"] == 10 and q["title"] == "Bodyweight circuit"   # no minutes in titles: players edit them
    assert "not a medical assessment" in r["safety_note"] and r["health_candidate"] is None
    assert sc.workout_route({"goal": "routine", "start": "consistent", "environment": "gym",
                             "health_scope": "also_health"})["health_candidate"]


def test_ai_route_validator_bounds_the_model_and_rejects_setup_first_missions():
    rules = sc.career_route({"outcome": "portfolio"}, 60)
    ok = {"summary": "x", "milestones": ["Practise APIs"], "quests": [{"title": "Build a tiny API", "minutes": 10,
          "description": "Write an endpoint that returns a greeting and save its response.", "criteria": ["Response saved"]}]}
    assert sc.validate_ai_route(ok, rules)
    assert not sc.validate_ai_route(ok | {"quests": []}, rules)
    assert not sc.validate_ai_route(ok | {"quests": [{"title": "Marathon", "minutes": 240, "criteria": []}]}, rules)
    assert sc.validate_ai_route(ok | {"milestones": ["Step one", "Step two", "Step three", "Step four"]}, rules)   # trimmed later
    assert not sc.validate_ai_route(ok | {"milestones": ["ok fine", 42]}, rules)
    for setup in ("Name your next skill", "Choose a target role", "Plan your week", "Set up a LinkedIn profile"):
        assert not sc.validate_ai_route(ok | {"quests": [{"title": setup, "minutes": 10, "criteria": ["Done"]}]}, rules), setup
