"""One true line after an act (CHAR-02). A fixed, reviewed set: AI never writes one.

Every line describes what was done, never the person, and never mentions a gap, a count or a comparison.
"""
from __future__ import annotations

BY_TEMPLATE: dict[str, str] = {
    "health.walk": "You took the walk.", "health.strength": "You did the work, set by set.", "health.mobility": "You gave your body ten quiet minutes.",
    "body.wind_down": "You let the day end gently.", "activation.body": "You said ten minutes, and you walked them.",
    "mind.phone_away": "You kept the time you set aside.", "mind.one_thing": "You stayed with one thing.",
    "mind.good_things": "You noticed what went well.", "mind.small_promise": "You kept a promise to yourself.",
    "activation.mind": "You kept those ten minutes for yourself.",
    "wealth.budget_review": "You looked for yourself.", "wealth.pause": "You paused before spending.", "wealth.learn_finance": "You can explain it now.",
    "activation.money.review": "You looked for yourself.",
    "connection.call_family": "You said you would call, and you did.", "connection.reach_out": "You reached out first.",
    "connection.time_together": "You made time for someone today.", "activation.relationships": "You reached out first.",
    "contribution.make": "You made something other people can use.", "contribution.help": "You gave your time to someone learning.",
    "wisdom.decision_review": "You looked back honestly, and took something forward.", "work.home_task": "You made home a little easier for everyone.",
    "wisdom.read": "You gave a book your whole attention.", "learning.love": "You made room for something you love.",
    "learning.sketch": "You made something that wasn’t there before.", "learning.phrase": "You learned to say something new.",
    "activation.learning": "You made room for something you love.",
}
BY_SKILL: dict[tuple[str, str], str] = {
    ("body", "endurance"): "You kept moving.", ("body", "strength"): "You did the work, set by set.", ("body", "mobility"): "You gave your body some care.",
    ("body", "nutrition"): "You fed yourself well.", ("body", "recovery"): "You let yourself rest.", ("body", "sleep"): "You let the day end gently.",
    ("mind", "focus"): "You stayed with one thing.", ("mind", "digital_balance"): "You kept the time you set aside.",
    ("mind", "self_discipline"): "You kept a promise to yourself.", ("mind", "resilience"): "You took a moment for yourself.",
    ("money", "financial_discipline"): "You looked before you spent.", ("money", "financial_literacy"): "You know one thing more about money.",
    ("money", "investing"): "You thought about later, today.",
    ("relationships", "family"): "You showed up for your family.", ("relationships", "friendship"): "You made time for a friend.",
    ("relationships", "empathy"): "You listened.", ("relationships", "social_intelligence"): "You made it easier for someone else.",
    ("relationships", "community"): "You showed up for the people around you.",
    ("work", "earning_power"): "You put a real hour into your work.", ("work", "communication"): "You said it clearly, for the people who needed it.",
    ("work", "decision_making"): "You took the time to decide.", ("work", "creation"): "You made something other people can use.",
    ("work", "innovation"): "You tried it a new way.", ("work", "leadership"): "You helped others move.",
    ("work", "mentorship"): "You gave your time to someone learning.", ("work", "entrepreneurship"): "You built a little more of your own thing.",
    ("work", "caregiving_home"): "You took care of someone today.", ("work", "service"): "You gave your time to someone else.",
    ("learning", "knowledge"): "You followed your curiosity.", ("learning", "critical_thinking"): "You looked at it from another side.",
    ("learning", "creativity"): "You made something that wasn’t there before.", ("learning", "craft_hobbies"): "You made room for something you love.",
    ("learning", "languages"): "You learned to say something new.",
}


def pick(template_key: str | None, attribute: str, skill_key: str | None) -> tuple[str, str] | None:
    """(line key, line), or None when no line truly fits: silence is never explained."""
    if template_key in BY_TEMPLATE:
        return f"t:{template_key}"[:40], BY_TEMPLATE[template_key]
    base = (skill_key or "").split(".")[0]
    if (attribute, base) in BY_SKILL:
        return f"s:{attribute}.{base}"[:40], BY_SKILL[(attribute, base)]
    return None
