"""The fixed six-attribute model, its default skill trees and starter quest templates.

The catalogue is the seed for every new Player. Players can rename, hide, awaken
and add skills, but attribute keys are fixed so progression semantics stay
identical across every client (website, phone, wall dashboard).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .enums import AttributeKey, BlockCategory, QuestKind


@dataclass(frozen=True)
class SkillDef:
    key: str                     # stable slug, unique within the attribute
    name: str
    private: bool = False        # hidden from radar, reports and AI unless opted in
    sensitive: bool = False      # self-reported only; never interpreted as a diagnosis
    pattern_only: bool = False   # progresses only from computed behaviour patterns


@dataclass(frozen=True)
class AttributeDef:
    key: AttributeKey
    name: str
    epithet: str
    color: str
    glyph: str
    skills: tuple[SkillDef, ...]
    # Protected-time categories that may host quests for this attribute.
    hostable_in: frozenset[BlockCategory] = field(default_factory=frozenset)


ATTRIBUTES: dict[AttributeKey, AttributeDef] = {
    AttributeKey.HEALTH: AttributeDef(
        AttributeKey.HEALTH, "Health", "The body that carries everything else", "#4FE3A1", "pulse",
        (
            SkillDef("strength", "Strength"),
            SkillDef("endurance", "Endurance"),
            SkillDef("mobility", "Mobility"),
            SkillDef("nutrition", "Nutrition"),
            SkillDef("recovery", "Recovery"),
            SkillDef("mental_wellbeing", "Mental Well-being", sensitive=True),
        ),
        hostable_in=frozenset({BlockCategory.EXERCISE}),
    ),
    AttributeKey.WEALTH: AttributeDef(
        AttributeKey.WEALTH, "Wealth", "Earning power and the freedom it buys", "#F4C25B", "rise",
        (
            SkillDef("earning_power", "Earning Power"),
            SkillDef("financial_literacy", "Financial Literacy"),
            SkillDef("investing", "Investing"),
            SkillDef("entrepreneurship", "Entrepreneurship"),
            SkillDef("financial_discipline", "Financial Discipline"),
        ),
    ),
    AttributeKey.WISDOM: AttributeDef(
        AttributeKey.WISDOM, "Wisdom", "Seeing clearly and thinking well", "#62A8FF", "eye",
        (
            SkillDef("knowledge", "Knowledge"),
            SkillDef("critical_thinking", "Critical Thinking"),
            SkillDef("decision_making", "Decision-making"),
            SkillDef("communication", "Communication"),
            SkillDef("creativity", "Creativity"),
            SkillDef("perspective", "Perspective"),
        ),
    ),
    AttributeKey.CONNECTION: AttributeDef(
        AttributeKey.CONNECTION, "Connection", "The people who make it worth it", "#FF86B0", "rings",
        (
            SkillDef("family", "Family"),
            SkillDef("friendship", "Friendship"),
            SkillDef("intimacy", "Intimacy", private=True),
            SkillDef("empathy", "Empathy"),
            SkillDef("social_intelligence", "Social Intelligence"),
            SkillDef("community", "Community"),
        ),
        hostable_in=frozenset({BlockCategory.RELATIONSHIP}),
    ),
    AttributeKey.CHARACTER: AttributeDef(
        AttributeKey.CHARACTER, "Character", "Who you are when it's hard", "#B392FF", "shield",
        (
            SkillDef("discipline", "Discipline", pattern_only=True),
            SkillDef("integrity", "Integrity"),
            SkillDef("courage", "Courage"),
            SkillDef("resilience", "Resilience", pattern_only=True),
            SkillDef("accountability", "Accountability", pattern_only=True),
            SkillDef("emotional_regulation", "Emotional Regulation"),
        ),
    ),
    AttributeKey.CONTRIBUTION: AttributeDef(
        AttributeKey.CONTRIBUTION, "Contribution", "What you add to the world", "#FF9B5E", "spark",
        (
            SkillDef("creation", "Creation"),
            SkillDef("service", "Service"),
            SkillDef("leadership", "Leadership"),
            SkillDef("mentorship", "Mentorship"),
            SkillDef("innovation", "Innovation"),
            SkillDef("impact", "Impact"),
        ),
    ),
}


def skill_count() -> int:
    return sum(len(a.skills) for a in ATTRIBUTES.values())


@dataclass(frozen=True)
class QuestTemplate:
    """A reusable, life-oriented quest the planner can offer when a prioritised
    attribute has no user-created quests. Templates are suggestions: the Player
    accepts them into a plan; they never accumulate as backlog."""

    key: str
    attribute: AttributeKey
    skill: str
    kind: QuestKind
    title: str
    description: str
    expected_outcome: str
    completion_criteria: tuple[str, ...]
    difficulty: int           # 1..5
    estimated_minutes: int
    minimum_minutes: int      # trimmed version for low-energy and minimum days
    host_category: BlockCategory | None = None  # may run inside this protected block


STARTER_TEMPLATES: tuple[QuestTemplate, ...] = (
    QuestTemplate("health.walk", AttributeKey.HEALTH, "recovery", QuestKind.DAILY, "Phone-free walk",
                  "A walk without your phone, at an easy pace.", "A clearer head and some movement",
                  ("Walk for the full time", "Leave the phone behind or in airplane mode"), 1, 20, 10,
                  BlockCategory.EXERCISE),
    QuestTemplate("health.strength", AttributeKey.HEALTH, "strength", QuestKind.DAILY, "Strength session",
                  "A full-body strength session at a weight you can control.", "A logged session with weights and reps",
                  ("Complete every planned set", "Log weights and reps"), 3, 45, 25, BlockCategory.EXERCISE),
    QuestTemplate("health.mobility", AttributeKey.HEALTH, "mobility", QuestKind.SIDE, "Mobility reset",
                  "Ten minutes of hips, shoulders and spine.", "Less stiffness", ("Hold each position 45 seconds",), 1, 10, 5),
    QuestTemplate("wealth.budget_review", AttributeKey.WEALTH, "financial_discipline", QuestKind.DAILY, "Weekly money review",
                  "Compare this week's spending with your budget.", "Know where the money went",
                  ("Categorise every transaction", "Write one adjustment for next week"), 2, 25, 15),
    QuestTemplate("wealth.learn_finance", AttributeKey.WEALTH, "financial_literacy", QuestKind.SIDE, "One money concept",
                  "Learn one personal-finance concept and explain it in three lines.", "A concept you can explain",
                  ("Write the three-line explanation",), 2, 20, 10),
    QuestTemplate("wisdom.read", AttributeKey.WISDOM, "knowledge", QuestKind.DAILY, "Deep reading",
                  "Read a serious book with notes.", "Notes you can revisit", ("Read for the full time", "Write 3 notes"), 2, 30, 15),
    QuestTemplate("wisdom.decision_review", AttributeKey.WISDOM, "decision_making", QuestKind.SIDE, "Decision review",
                  "Revisit one past decision now that you know the outcome.", "One lesson about how you decide",
                  ("Write what you expected", "Write what happened and one lesson"), 2, 15, 10),
    QuestTemplate("wisdom.draw", AttributeKey.WISDOM, "creativity", QuestKind.EXPLORATION, "Draw the machine",
                  "Sketch by hand how something you use every day works, before looking it up.",
                  "A drawing that shows what you really understand", ("Draw first, check after", "Circle what you got wrong"), 2, 20, 10),
    QuestTemplate("connection.call_family", AttributeKey.CONNECTION, "family", QuestKind.SIDE, "Call home",
                  "A short call with family. No agenda.", "A real conversation",
                  ("Call", "Note one thing you learned about their week"), 1, 15, 10, BlockCategory.RELATIONSHIP),
    QuestTemplate("connection.reach_out", AttributeKey.CONNECTION, "friendship", QuestKind.SIDE, "Reach out",
                  "Message a friend you haven't spoken to in a month and suggest a plan.", "A plan with a friend",
                  ("Send the message", "Propose a time"), 1, 10, 5, BlockCategory.RELATIONSHIP),
    QuestTemplate("character.hard_thing", AttributeKey.CHARACTER, "courage", QuestKind.CHALLENGE, "One uncomfortable thing",
                  "Do one thing you've been avoiding because it's uncomfortable.", "Avoidance turned into action",
                  ("Name it before you start", "Do it", "Write how it went"), 3, 20, 10),
    QuestTemplate("character.pause", AttributeKey.CHARACTER, "emotional_regulation", QuestKind.SIDE, "Name it",
                  "When something upsets you today, name the feeling before you respond.", "One calmer response",
                  ("Write the situation and the feeling",), 1, 5, 5),
    QuestTemplate("contribution.make", AttributeKey.CONTRIBUTION, "creation", QuestKind.DAILY, "Make something",
                  "Spend focused time building something other people could use.", "Visible progress on a creation",
                  ("Ship or save one concrete increment",), 3, 45, 20),
    QuestTemplate("contribution.help", AttributeKey.CONTRIBUTION, "mentorship", QuestKind.SIDE, "Teach one thing",
                  "Help someone learn something you know well.", "Someone else gets better", ("Explain it", "Check they understood"), 2, 20, 10),
)
