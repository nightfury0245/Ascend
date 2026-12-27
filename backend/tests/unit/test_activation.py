from app.domain import activation as act
from app.domain.catalogue import ACTIVATION_MISSIONS, ATTRIBUTES
from app.domain.enums import ATTRIBUTE_ORDER, AttributeKey

MINE = act.Facts(is_activation_quest=True)


def test_happy_path_walks_every_stage_in_order():
    s = "initialized"
    for event, facts in [("activation.landing_viewed", act.Facts()), ("activation.primary_cta_impressed", act.Facts()),
                         ("quest.opened", MINE), ("quest.started", act.Facts(True, quest_started=True)),
                         ("quest.outcome_recorded", act.Facts(True, True, True)), ("reward.receipt_viewed", MINE),
                         ("activation.target_skipped", act.Facts())]:
        s = act.transition(s, event, facts)
    assert s == "activated"


def test_never_moves_backwards_or_past_the_end():
    assert act.transition("quest_started", "activation.landing_viewed", act.Facts()) == "quest_started"
    assert act.transition("activated", "activation.exited", act.Facts()) == "activated"
    assert act.transition("exited", "quest.opened", MINE) == "exited"


def test_claims_need_server_facts():
    assert act.transition("mission_selected", "quest.started", MINE) == "mission_selected"           # not started
    assert act.transition("quest_started", "quest.outcome_recorded", MINE) == "quest_started"         # not done
    assert act.transition("quest_started", "quest.opened", act.Facts()) == "quest_started"            # other quest
    assert act.transition("quest_opened", "reward.receipt_viewed", MINE) == "quest_opened"            # no outcome yet
    assert act.transition("quest_started", "activation.target_saved", act.Facts()) == "quest_started"  # before receipt
    assert act.transition("initialized", "activation.primary_cta_activated", act.Facts()) == "initialized"


def test_exit_is_allowed_before_activation():
    assert act.transition("quest_started", "activation.exited", act.Facts()) == "exited"


def test_context_allow_list():
    lanes = {"money"}
    assert act.validate_context({"lane": "money", "entry_point": "rail"}, lanes) is None
    assert act.validate_context({"goal_text": "x"}, lanes)
    assert act.validate_context({"lane": "wealth"}, lanes)
    assert act.validate_context({"entry_point": "x" * 40}, lanes)


def test_career_has_no_setup_mission_and_setup_events_are_their_own_class():
    from app.domain.catalogue import RETIRED_ACTIVATION_KEYS
    from app.domain.enums import AttributeKey
    assert AttributeKey.WORK not in ACTIVATION_MISSIONS and "activation.career" in RETIRED_ACTIVATION_KEYS
    assert all(act.event_class(e) == "setup" for e in act.EVENTS if e.startswith("setup."))
    assert act.event_class("quest.started") == "attempt" and act.event_class("activation.landing_viewed") == "journey"
    assert set(map(act.event_class, act.EVENTS)) <= set(act.EVENT_CLASSES)
    assert "setup.scan_opened" not in act.SERVER_ONLY and "setup.route_drafted" in act.SERVER_ONLY
    for e in (x for x in act.EVENTS if x.startswith("setup.")):   # setup never moves the journey
        assert act.transition("mission_choice_opened", e, act.Facts()) == "mission_choice_opened"


def test_every_lane_has_a_short_safe_first_mission():
    assert set(ACTIVATION_MISSIONS) == set(ATTRIBUTE_ORDER) - {AttributeKey.WORK}
    for lane, mission in ACTIVATION_MISSIONS.items():
        q = mission.quest
        assert 5 <= q.estimated_minutes <= 10 and 0 < q.minimum_minutes < q.estimated_minutes
        assert q.skill in {s.key for s in ATTRIBUTES[lane].skills}
        assert mission.why and mission.fallback and q.completion_criteria
        assert "password" not in q.title.lower()
        from app.domain.catalogue import RETIRED_ACTIVATION_KEYS
        assert q.key not in RETIRED_ACTIVATION_KEYS
    assert "hello" in ACTIVATION_MISSIONS[AttributeKey.RELATIONSHIPS].fallback.lower()
    assert ACTIVATION_MISSIONS[AttributeKey.MIND].quest.title == "Put your phone away for ten minutes"
    assert ACTIVATION_MISSIONS[AttributeKey.MONEY].quest.title == "Write down what you spent today"
