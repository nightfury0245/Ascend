"""Deterministic engagement-loop probes, separate from the real Strata requests."""
import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain import feedback as fb
from app.domain import progression as pg
from app.domain.catalogue import ATTRIBUTES
from app.domain.config import ProgressionConfig
from app.domain.enums import AttributeKey, EvidenceKind, Feel, HelpLevel, QuestKind, QuestOutcome, SkillState
from app.domain.scans import ENVIRONMENTS, STARTS, WORKOUT_GOALS, build_route, validate_ai_route
from app.ai.gateway import deterministic_goal


def probes() -> dict:
    cfg = ProgressionConfig()
    now = datetime(2026, 11, 14, 10, tzinfo=timezone.utc)
    career_size = len(ATTRIBUTES[AttributeKey.CAREER].skills)
    state, evidence, progression = SkillState.UNDISCOVERED, [], []
    for n in range(1, 7):
        at = now + timedelta(days=n - 1)
        evidence.append(pg.Evidence(str(n), "career-practice", EvidenceKind.QUEST, at, at.date(),
                                    QuestOutcome.CLEARED, 1, HelpLevel.NONE, True))
        result = pg.evaluate_skill_state(state, evidence, at, cfg)
        progression.append({"quest_number": n, "input": {"difficulty": 1, "outcome": "cleared", "days": n},
                            "output": {"state_before": state.name, "state_after": result.state.name,
                                       "radar_score": pg.development_score([result.state], career_size),
                                       "next_rule": result.next_rule.description if result.next_rule else None}})
        state = result.state
    rewards = []
    for outcome in QuestOutcome:
        for minutes in (2, 5, 10):
            award = pg.quest_xp(pg.QuestAwardInput("example", QuestKind.DAILY, 1, 10, outcome), cfg)
            eligible = outcome == QuestOutcome.CLEARED and minutes >= 5
            bridge = max(0, cfg.level_base - award.amount) if eligible else 0
            rewards.append({"input": {"outcome": outcome.value, "actual_minutes": minutes, "estimated_minutes": 10,
                                       "minimum_minutes": 5, "started": True, "is_activation_quest": True},
                            "output": {"quest_xp": award.amount, "first_clear_bridge_preview": bridge,
                                       "total_preview": award.amount + bridge, "level_preview": pg.player_level(award.amount + bridge, cfg).level}})
    workouts = []
    for goal in WORKOUT_GOALS:
        for start in STARTS:
            for place in ENVIRONMENTS:
                data = {"goal": goal, "start": start, "environment": place, "sports": ["badminton"], "days": 3}
                route = build_route("workout", data, 10)
                workouts.append({"input": {"lane": "workout", "answers": data, "available_minutes": 10},
                                 "output": route, "flags": ["over_available_minutes"] if route["quests"][0]["minutes"] > 10 else []})
    career_capacity = []
    for minutes in (0, 3, 5, 10, 30, 60):
        route = build_route("career", {"outcome": "interview"}, minutes)
        career_capacity.append({"input": {"outcome": "interview", "available_minutes": minutes},
                                "output": route,
                                "over_budget": route["quests"][0]["minutes"] > minutes})
    bored = fb.Feedback(QuestOutcome.CLEARED, 5, Feel.RIGHT, 1, help=HelpLevel.NONE)
    adaptations = fb.adaptations(bored, skill_name="Knowledge", difficulty=1, estimated_minutes=10,
                                 previous_for_skill=[fb.PastAttempt(QuestOutcome.CLEARED, Feel.RIGHT, HelpLevel.NONE, 1)])
    rules = build_route("career", {"outcome": "learn_skill"}, 10)
    validator = []
    for label, title, criteria, description in (
        ("empty_criteria", "Complete one Python exercise", [], "Save a function and test it."),
        ("vague_criteria", "Complete one Python exercise", ["Done"], "Do something useful."),
        ("missing_description", "Complete one Python exercise", ["Saved"], ""),
        ("setup_title", "Name your next skill", ["Named"], "Write a name."),
        ("setup_disguised_in_description", "Complete your Career checkpoint", ["Skill selected"], "Choose the skill you want to learn."),
    ):
        candidate = {"summary": "Your next step", "milestones": ["First useful result"],
                     "quests": [{"title": title, "minutes": 10, "criteria": criteria, "description": description}]}
        validator.append({"case": label, "input": candidate, "accepted": validate_ai_route(candidate, rules)})
    routing = []
    for text, expected in (
        ("Go to bed earlier", "health"), ("A screen-free wind-down tonight", "health"),
        ("Get along better with my wife", "relationships"), ("Talk to my sister more often", "relationships"),
        ("Get a promotion", "career"), ("Get better at badminton", "workout"),
        ("Build a savings buffer", "money"), ("Learn Python", "career"),
    ):
        result = deterministic_goal(text).model_dump()
        routing.append({"input": text, "expected_lane": expected, "output": result, "matches_expected": result["attribute"] == expected})
    return {"method": "Real domain functions, synthetic inputs. XP bridge is an arithmetic policy preview, not a database transaction.",
            "progression": progression, "rewards": rewards, "workouts": workouts, "validator": validator,
            "career_capacity": career_capacity,
            "goal_fallback_routing": routing,
            "boredom_adaptation": {"input": {"two_engagement_ratings": [1, 1]},
                                   "domain_output": [{"code": a.code, "message": a.message, "change": a.change} for a in adaptations],
                                   "service_implemented_change_keys": ["difficulty", "capacity_delta_minutes"],
                                   "source": "app/services/quests.py:_adapt; vary_format is logged but not applied"},
            "counts": {"workout_cases": len(workouts), "workout_over_budget": sum(bool(r["flags"]) for r in workouts),
                       "reward_cases": len(rewards), "progression_cases": len(progression), "validator_cases": len(validator),
                       "career_capacity_cases": len(career_capacity), "goal_routing_cases": len(routing),
                       "goal_routing_mismatches": sum(not r["matches_expected"] for r in routing)}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = probes()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"counts": result["counts"], "progression": result["progression"],
                      "boredom_adaptation": result["boredom_adaptation"]}, indent=2))
