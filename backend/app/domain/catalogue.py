"""The six lanes, their default skill trees and starter quest templates.

The catalogue is the seed for every new Player. Players can rename, hide, awaken
and add skills, but attribute keys are fixed so progression semantics stay
identical across every client (website, phone, wall dashboard).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .enums import AttributeKey, BlockCategory, QuestKind

CATALOGUE_VERSION = "lanes-v2"


@dataclass(frozen=True)
class SkillDef:
    key: str                     # stable slug, unique within the attribute
    name: str
    private: bool = False        # hidden from radar, reports and AI unless opted in
    sensitive: bool = False      # self-reported only; never interpreted as a diagnosis
    pattern_only: bool = False   # progresses only from computed behaviour patterns
    group: str = ""              # subheading inside the lane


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
    AttributeKey.BODY: AttributeDef(
        AttributeKey.BODY, "Body", "Move, eat, sleep, recover", "#4FE3A1", "pulse",
        (
            SkillDef("strength", "Strength", group="Workout"),
            SkillDef("endurance", "Endurance", group="Workout"),
            SkillDef("mobility", "Mobility", group="Workout"),
            SkillDef("nutrition", "Nutrition", group="Care"),
            SkillDef("recovery", "Recovery", group="Care"),
            SkillDef("sleep", "Sleep", group="Care"),
        ),
        hostable_in=frozenset({BlockCategory.EXERCISE}),
    ),
    AttributeKey.MIND: AttributeDef(
        AttributeKey.MIND, "Mind", "Calm, focus, balance", "#B392FF", "wave",
        (
            SkillDef("mental_wellbeing", "Mental Well-being", sensitive=True),
            SkillDef("focus", "Focus"),
            SkillDef("digital_balance", "Digital Balance"),
            SkillDef("self_discipline", "Self-discipline"),
            SkillDef("resilience", "Resilience"),
        ),
        hostable_in=frozenset({BlockCategory.LEISURE}),
    ),
    AttributeKey.MONEY: AttributeDef(
        AttributeKey.MONEY, "Money", "Earn, save, spend with intent", "#F4C25B", "rise",
        (
            SkillDef("financial_discipline", "Financial Discipline"),
            SkillDef("financial_literacy", "Financial Literacy"),
            SkillDef("investing", "Investing"),
        ),
    ),
    AttributeKey.RELATIONSHIPS: AttributeDef(
        AttributeKey.RELATIONSHIPS, "Relationships", "Family, partner, friends", "#FF86B0", "rings",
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
    AttributeKey.WORK: AttributeDef(
        AttributeKey.WORK, "Work & Contribution", "Your job, studies, home and giving back", "#FF9B5E", "spark",
        (
            SkillDef("earning_power", "Earning Power"),
            SkillDef("communication", "Communication"),
            SkillDef("decision_making", "Decision-making"),
            SkillDef("creation", "Creation"),
            SkillDef("innovation", "Innovation"),
            SkillDef("leadership", "Leadership"),
            SkillDef("mentorship", "Mentorship"),
            SkillDef("entrepreneurship", "Entrepreneurship"),
            SkillDef("caregiving_home", "Caregiving & Home"),
            SkillDef("service", "Service"),
        ),
    ),
    AttributeKey.LEARNING: AttributeDef(
        AttributeKey.LEARNING, "Learning", "Skills, reading, hobbies, creativity", "#62A8FF", "eye",
        (
            SkillDef("knowledge", "Knowledge"),
            SkillDef("critical_thinking", "Critical Thinking"),
            SkillDef("creativity", "Creativity"),
            SkillDef("craft_hobbies", "Craft & Hobbies"),
            SkillDef("languages", "Languages"),
        ),
        hostable_in=frozenset({BlockCategory.LEISURE}),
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


def _t(key, attr, skill, kind, title, desc, outcome, crit, diff, est, minimum, host=None) -> QuestTemplate:
    return QuestTemplate(key, attr, skill, kind, title, desc, outcome, crit, diff, est, minimum, host)


_A, _K, _H = AttributeKey, QuestKind, BlockCategory
# Keys are stored on quests (template_key), so older ones keep their original names across lane changes.
STARTER_TEMPLATES: tuple[QuestTemplate, ...] = (
    _t("health.walk", _A.BODY, "endurance", _K.DAILY, "Phone-free walk", "A walk without your phone, at an easy pace.",
       "A clearer head and some movement", ("Walk for the full time", "Leave the phone behind or in airplane mode"), 1, 20, 10, _H.EXERCISE),
    _t("health.strength", _A.BODY, "strength", _K.DAILY, "Strength session",
       "A full-body strength session at a weight you can control.", "A logged session with weights and reps",
       ("Complete every planned set", "Log weights and reps"), 3, 45, 25, _H.EXERCISE),
    _t("health.mobility", _A.BODY, "mobility", _K.SIDE, "Mobility reset", "Ten minutes of hips, shoulders and spine.",
       "Less stiffness", ("Hold each position 45 seconds",), 1, 10, 5),
    _t("body.wind_down", _A.BODY, "sleep", _K.SIDE, "Wind down without a screen", "Give the last ten minutes before bed to something quiet.",
       "An easier end to the day", ("Ten minutes before bed, no screen",), 1, 10, 5),
    _t("mind.phone_away", _A.MIND, "digital_balance", _K.DAILY, "Phone away for fifteen minutes",
       "Put it in another room and give your attention a rest.", "Fifteen minutes with your attention to yourself",
       ("Fifteen minutes, phone out of reach",), 1, 15, 5),
    _t("mind.one_thing", _A.MIND, "focus", _K.SIDE, "One thing at a time",
       "Pick one small task and stay with only that until the time is up.", "One thing done with your whole attention",
       ("One task, nothing else open",), 1, 15, 5),
    _t("mind.good_things", _A.MIND, "resilience", _K.SIDE, "Three good things", "Write down three things that went well, however small.",
       "Three things worth remembering", ("Three things written down",), 1, 5, 2),
    _t("mind.small_promise", _A.MIND, "self_discipline", _K.SIDE, "Keep one small promise",
       "Tell yourself one small thing you’ll do today, then do it.", "A promise to yourself, kept", ("The thing you said is done",), 1, 10, 5),
    _t("wealth.budget_review", _A.MONEY, "financial_discipline", _K.DAILY, "Weekly money review",
       "Compare this week's spending with what you planned. The amounts stay in your own notes.", "Know where the money went",
       ("Look through the week’s spending", "Write one adjustment for next week"), 2, 25, 10),
    _t("wealth.pause", _A.MONEY, "financial_discipline", _K.SIDE, "No impulse buy today", "You log the choice, never an amount.",
       "You kept to what you’d planned", ("You kept to what you’d planned",), 1, 5, 2),
    _t("wealth.learn_finance", _A.MONEY, "financial_literacy", _K.SIDE, "One money concept",
       "Learn one personal-finance concept and explain it in three lines.", "A concept you can explain",
       ("Write the three-line explanation",), 2, 15, 10),
    _t("connection.call_family", _A.RELATIONSHIPS, "family", _K.SIDE, "Call home", "A short call with family. No agenda.",
       "A real conversation", ("You called",), 1, 15, 10, _H.RELATIONSHIP),
    _t("connection.reach_out", _A.RELATIONSHIPS, "friendship", _K.SIDE, "Reach out",
       "Message a friend you’d like to hear from and suggest a plan.", "A plan with a friend",
       ("Send the message", "Propose a time"), 1, 10, 5, _H.RELATIONSHIP),
    _t("connection.time_together", _A.RELATIONSHIPS, "family", _K.DAILY, "Time together",
       "Half an hour with someone you love, phones away.", "Time that was only theirs", ("Thirty minutes together",), 1, 30, 10, _H.RELATIONSHIP),
    _t("contribution.make", _A.WORK, "creation", _K.DAILY, "Make something",
       "Spend focused time building something other people could use.", "Visible progress on a creation",
       ("Ship or save one concrete part",), 3, 45, 15),
    _t("contribution.help", _A.WORK, "mentorship", _K.SIDE, "Teach one thing", "Help someone learn something you know well.",
       "Someone else gets better", ("Explain it", "Check they understood"), 2, 15, 10),
    _t("wisdom.decision_review", _A.WORK, "decision_making", _K.SIDE, "Decision review",
       "Revisit one past decision now that you know the outcome.", "One lesson about how you decide",
       ("Write what you expected", "Write what happened and one lesson"), 2, 15, 10),
    _t("work.home_task", _A.WORK, "caregiving_home", _K.SIDE, "One thing for the home", "One job at home that makes the week easier for everyone.",
       "A lighter week at home", ("The job is done",), 1, 15, 5),
    _t("wisdom.read", _A.LEARNING, "knowledge", _K.DAILY, "Deep reading", "Read a book you care about, with notes.",
       "Notes you can revisit", ("Read for the full time", "Write 3 notes"), 2, 30, 10),
    _t("learning.love", _A.LEARNING, "craft_hobbies", _K.SIDE, "Fifteen minutes on something you love", "Any level. It’s for its own sake.",
       "Time that was just for you", ("Fifteen minutes, just for you",), 1, 15, 5),
    _t("learning.sketch", _A.LEARNING, "creativity", _K.SIDE, "Make something small", "A sketch, a tune, a paragraph, a dish. Nobody has to see it.",
       "Something that didn’t exist before", ("One small thing made",), 1, 15, 5),
    _t("learning.phrase", _A.LEARNING, "languages", _K.EXPLORATION, "Learn one phrase in a new language",
       "Pick any language you’re curious about.", "A phrase you can say", ("You can say it out loud",), 1, 10, 5),
)


@dataclass(frozen=True)
class ActivationMission:
    """Act I: one 5-10 minute first step per lane. No connector, camera, credentials or private data needed."""
    quest: QuestTemplate
    why: str          # why this is the first move for the lane
    fallback: str     # the smaller honest step


# Work & Contribution has no Act I mission: its first real action comes from the scan route (ONB-02).
# Retired keys stay listed so old quests can be corrected.
RETIRED_ACTIVATION_KEYS = ("activation.career", "activation.money", "activation.health")


def _m(key, attr, skill, title, desc, outcome, crit, est, why, fallback) -> ActivationMission:
    return ActivationMission(QuestTemplate(key, attr, skill, QuestKind.DAILY, title, desc, outcome, crit, 1, est, 2), why, fallback)


ACTIVATION_MISSIONS: dict[AttributeKey, ActivationMission] = {m.quest.attribute: m for m in (
    _m("activation.body", _A.BODY, "endurance", "Walk for ten minutes", "Step outside, or walk indoors. Any pace. Stop if anything hurts.",
       "You walked for ten minutes", ("You walked for ten minutes",), 10,
       "It starts your Body lane with something you can repeat.", "Smaller step: two minutes on your feet."),
    _m("activation.mind", _A.MIND, "digital_balance", "Put your phone away for ten minutes",
       "Leave it in another room and do nothing in particular.", "Ten minutes, phone out of reach", ("Ten minutes, phone out of reach",), 10,
       "Ten quiet minutes are a real start.", "Smaller step: two minutes with the screen face down."),
    _m("activation.money.review", _A.MONEY, "financial_discipline", "Write down what you spent today",
       "What you bought, not how much. It stays with you; no amounts or account details are needed here.",
       "Today’s spending is written down", ("Today’s spending is written down",), 5,
       "Looking is the first move.", "Smaller step: write down one thing you bought."),
    _m("activation.relationships", _A.RELATIONSHIPS, "friendship", "Send a message to someone you miss", "One line is plenty.",
       "The message is sent", ("The message is sent",), 5,
       "Relationships grow from small, real contact.", "Smaller step: one short hello."),
    _m("activation.learning", _A.LEARNING, "craft_hobbies", "Spend ten minutes on something you love", "No goal and no result needed.",
       "Ten minutes, just for you", ("Ten minutes, just for you",), 10,
       "Learning starts with what you enjoy.", "Smaller step: two minutes of it."),
)}
