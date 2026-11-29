"""The five Core Lanes, its default skill trees and starter quest templates.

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
    AttributeKey.MONEY: AttributeDef(
        AttributeKey.MONEY, "Money", "Day-to-day stability and intentional spending", "#F4C25B", "rise",
        (
            SkillDef("financial_discipline", "Financial Discipline"),
            SkillDef("financial_literacy", "Financial Literacy"),
            SkillDef("investing", "Investing"),
        ),
    ),
    AttributeKey.CAREER: AttributeDef(
        AttributeKey.CAREER, "Career", "Craft, job search and professional momentum", "#62A8FF", "eye",
        (
            SkillDef("earning_power", "Earning Power"),
            SkillDef("knowledge", "Knowledge"),
            SkillDef("communication", "Communication"),
            SkillDef("critical_thinking", "Critical Thinking"),
            SkillDef("decision_making", "Decision-making"),
            SkillDef("creation", "Creation"),
            SkillDef("innovation", "Innovation"),
            SkillDef("leadership", "Leadership"),
            SkillDef("mentorship", "Mentorship"),
            SkillDef("entrepreneurship", "Entrepreneurship"),
        ),
    ),
    AttributeKey.RELATIONSHIPS: AttributeDef(
        AttributeKey.RELATIONSHIPS, "Relationships", "Deliberate care for the people you choose", "#FF86B0", "rings",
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
    AttributeKey.WORKOUT: AttributeDef(
        AttributeKey.WORKOUT, "Workout", "Training and physical activity", "#FF9B5E", "bolt",
        (
            SkillDef("strength", "Strength"),
            SkillDef("endurance", "Endurance"),
            SkillDef("mobility", "Mobility"),
        ),
        hostable_in=frozenset({BlockCategory.EXERCISE}),
    ),
    AttributeKey.HEALTH: AttributeDef(
        AttributeKey.HEALTH, "Health", "Recovery, energy and sustainable routines", "#4FE3A1", "pulse",
        (
            SkillDef("recovery", "Recovery"),
            SkillDef("nutrition", "Nutrition"),
            SkillDef("mental_wellbeing", "Mental Well-being", sensitive=True),
        ),
        hostable_in=frozenset({BlockCategory.EXERCISE}),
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


# Keys are stored on quests (template_key), so they stay stable across the Core Lanes V1 migration.
STARTER_TEMPLATES: tuple[QuestTemplate, ...] = (
    QuestTemplate("health.walk", AttributeKey.HEALTH, "recovery", QuestKind.DAILY, "Phone-free walk",
                  "A walk without your phone, at an easy pace.", "A clearer head and some movement",
                  ("Walk for the full time", "Leave the phone behind or in airplane mode"), 1, 20, 10,
                  BlockCategory.EXERCISE),
    QuestTemplate("health.strength", AttributeKey.WORKOUT, "strength", QuestKind.DAILY, "Strength session",
                  "A full-body strength session at a weight you can control.", "A logged session with weights and reps",
                  ("Complete every planned set", "Log weights and reps"), 3, 45, 25, BlockCategory.EXERCISE),
    QuestTemplate("health.mobility", AttributeKey.WORKOUT, "mobility", QuestKind.SIDE, "Mobility reset",
                  "Ten minutes of hips, shoulders and spine.", "Less stiffness", ("Hold each position 45 seconds",), 1, 10, 5),
    QuestTemplate("wealth.budget_review", AttributeKey.MONEY, "financial_discipline", QuestKind.DAILY, "Weekly money review",
                  "Compare this week's spending with your budget.", "Know where the money went",
                  ("Categorise every transaction", "Write one adjustment for next week"), 2, 25, 15),
    QuestTemplate("wealth.learn_finance", AttributeKey.MONEY, "financial_literacy", QuestKind.SIDE, "One money concept",
                  "Learn one personal-finance concept and explain it in three lines.", "A concept you can explain",
                  ("Write the three-line explanation",), 2, 20, 10),
    QuestTemplate("wisdom.read", AttributeKey.CAREER, "knowledge", QuestKind.DAILY, "Deep reading",
                  "Read a serious book with notes.", "Notes you can revisit", ("Read for the full time", "Write 3 notes"), 2, 30, 15),
    QuestTemplate("wisdom.decision_review", AttributeKey.CAREER, "decision_making", QuestKind.SIDE, "Decision review",
                  "Revisit one past decision now that you know the outcome.", "One lesson about how you decide",
                  ("Write what you expected", "Write what happened and one lesson"), 2, 15, 10),
    QuestTemplate("connection.call_family", AttributeKey.RELATIONSHIPS, "family", QuestKind.SIDE, "Call home",
                  "A short call with family. No agenda.", "A real conversation",
                  ("Call", "Note one thing you learned about their week"), 1, 15, 10, BlockCategory.RELATIONSHIP),
    QuestTemplate("connection.reach_out", AttributeKey.RELATIONSHIPS, "friendship", QuestKind.SIDE, "Reach out",
                  "Message a friend you haven't spoken to in a month and suggest a plan.", "A plan with a friend",
                  ("Send the message", "Propose a time"), 1, 10, 5, BlockCategory.RELATIONSHIP),
    QuestTemplate("contribution.make", AttributeKey.CAREER, "creation", QuestKind.DAILY, "Make something",
                  "Spend focused time building something other people could use.", "Visible progress on a creation",
                  ("Ship or save one concrete increment",), 3, 45, 20),
    QuestTemplate("contribution.help", AttributeKey.CAREER, "mentorship", QuestKind.SIDE, "Teach one thing",
                  "Help someone learn something you know well.", "Someone else gets better", ("Explain it", "Check they understood"), 2, 20, 10),
)


@dataclass(frozen=True)
class ActivationMission:
    """Act I: one 5-10 minute first step per lane. No connector, camera, credentials or private data needed."""
    quest: QuestTemplate
    why: str          # why this is the first move for the lane
    fallback: str     # the smaller honest step


# Career has no Act I mission: naming or choosing is setup, not progress (ACTIVATION_CORRECTION_2026-11-10).
# Its first real action comes from the Career Scan route. Retired keys stay listed so old quests can be corrected.
RETIRED_ACTIVATION_KEYS = ("activation.career", "activation.money", "activation.health")
ACTIVATION_MISSIONS: dict[AttributeKey, ActivationMission] = {m.quest.attribute: m for m in (
    ActivationMission(QuestTemplate(
        "activation.money.review", AttributeKey.MONEY, "financial_discipline", QuestKind.DAILY, "Review three recent purchases",
        "Check three recent purchases in your own records. Mark each as essential or optional and total them. "
        "Keep the amounts in your own notes; no account details are needed here.",
        "Three purchases reviewed and totalled", ("Three purchases classified", "Total saved privately"), 1, 5, 2),
        "You finish a small spending review you can use today.", "Smaller step: classify and total one purchase."),
    ActivationMission(QuestTemplate(
        "activation.relationships", AttributeKey.RELATIONSHIPS, "friendship", QuestKind.DAILY, "Send one message",
        "Send a short message to someone you'd like to hear from. No agenda needed.",
        "One message sent", ("Message sent",), 1, 5, 2),
        "Relationships grow from small, real contact.", "Smaller step: send one short hello to someone you trust."),
    ActivationMission(QuestTemplate(
        "activation.workout", AttributeKey.WORKOUT, "mobility", QuestKind.DAILY, "Five easy minutes of movement",
        "Walk, stretch or do gentle bodyweight moves at a pace that feels easy. Stop anything that hurts.",
        "Five minutes of easy movement", ("Moved for the time you chose",), 1, 5, 2),
        "It starts your Workout lane with something you can repeat.", "Smaller step: two minutes of standing stretches."),
    ActivationMission(QuestTemplate(
        "activation.health.unwind", AttributeKey.HEALTH, "recovery", QuestKind.DAILY, "Take five screen-free minutes",
        "Put your screen aside for five minutes and rest or read something on paper. Choose a comfortable place.",
        "Five screen-free minutes taken", ("Screen put aside", "Break taken"), 1, 5, 2),
        "You practise a recovery break instead of just scheduling one.", "Smaller step: take two screen-free minutes."),
)}
