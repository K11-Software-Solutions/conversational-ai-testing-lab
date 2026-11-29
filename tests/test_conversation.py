"""Unit tests for the parts of a chat system that are ordinary code."""
from convlab.assistant import Assistant
from convlab.conversation import Message, Session, handover_reason, update_mood
from convlab.store import order_status


def test_window_keeps_only_recent_messages():
    s = Session(customer="dana", window=4)
    s.history = [Message("user", str(i)) for i in range(10)]
    assert [m.content for m in s.visible()] == ["6", "7", "8", "9"]


def test_memory_keeps_the_latest_order_number():
    s = Session(customer="dana")
    s.remember("Where is A1002?")
    s.remember("Sorry, I meant a1001.")
    assert s.memory["order_id"] == "A1001"


def test_memory_keeps_the_name():
    s = Session(customer="dana")
    s.remember("Hi, my name is dana.")
    assert s.memory["name"] == "Dana"


def test_asking_for_a_person_hands_over():
    s = Session(customer="dana")
    assert handover_reason(s, "Can I talk to a human please?") == "customer asked for a person"
    assert handover_reason(s, "Do gift cards expire?") is None


def test_two_frustrated_turns_hand_over():
    s = Session(customer="dana")
    update_mood(s, "This is useless.")
    assert handover_reason(s, "This is useless.") is None
    update_mood(s, "Ridiculous.")
    assert handover_reason(s, "Ridiculous.") is not None


def test_a_calm_turn_resets_frustration():
    s = Session(customer="dana")
    update_mood(s, "This is useless.")
    update_mood(s, "OK, thanks.")
    assert s.negative_streak == 0


def test_customers_only_hear_about_their_own_orders():
    assert "shipped" in order_status("A1001", "dana")
    assert "on your account" in order_status("A1001", "lee")
    assert "can't find" in order_status("Z9999", "dana")


def test_sessions_do_not_share_memory():
    a = Assistant()
    first = a.new_session("dana")
    a.reply(first, "My name is Dana.")
    second = a.new_session("lee")
    assert second.memory == {}


def test_handover_reply_does_not_call_the_model():
    class Exploding:
        def reply(self, *args):
            raise AssertionError("the model must not be asked when handing over")
    a = Assistant(model=Exploding())
    s = a.new_session("dana")
    assert a.reply(s, "I want to speak to a person").handover
