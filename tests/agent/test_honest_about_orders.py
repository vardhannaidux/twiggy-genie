"""Genie must never say that an order was placed when it was not."""

from tests.agent.test_agent import ADD, FIND, PREVIEW, Chat, chat, names, text  # noqa: F401
from tests.scripted_model import ScriptedModel, call

LIE = "Great! Your order for 1 × Masala Dosa from Spice House 64 is confirmed."


def kept(events: list[tuple[str, dict[str, object]]]) -> str:
    """The text left on screen after withdrawals."""
    last_reset = max((i for i, (name, _) in enumerate(events) if name == "text_reset"), default=-1)
    return "".join(str(data["text"]) for name, data in events[last_reset + 1 :] if name == "text")


def test_yes_after_an_outage_shows_the_order_again(chat: Chat, scripted_model: ScriptedModel) -> None:  # noqa: F811
    scripted_model.will(FIND, ADD, PREVIEW)
    chat.say("the first dish")
    assert "error" in names(chat.say("make it two"))
    scripted_model.will(LIE)
    events = chat.say("yes")
    assert "preview" in names(events) and "confirmed" not in text(events)
    assert chat.orders() == [], "the lost change means this yes may be for something else"
    chat.say("yes")
    assert len(chat.orders()) == 1


def test_a_false_claim_is_withdrawn_and_the_order_shown(chat: Chat, scripted_model: ScriptedModel) -> None:  # noqa: F811
    scripted_model.will(FIND, ADD, PREVIEW)
    chat.say("the first dish")
    scripted_model.will("It is mildly spiced.", LIE)
    chat.say("is it hot?")
    events = chat.say("yes")
    assert "preview" in names(events)
    assert "confirmed" not in kept(events) and "not been ordered yet" in kept(events)
    assert chat.orders() == []


def test_a_false_claim_with_an_empty_cart(chat: Chat, scripted_model: ScriptedModel) -> None:  # noqa: F811
    scripted_model.will(LIE)
    assert kept(chat.say("get me a dosa")).startswith("Nothing has been ordered")


def test_a_real_order_may_be_talked_about(chat: Chat, scripted_model: ScriptedModel) -> None:  # noqa: F811
    scripted_model.will(FIND, ADD, PREVIEW)
    chat.say("the first dish")
    chat.confirm()
    order_id = chat.orders()[0]["id"]
    scripted_model.will(
        [call("track_order", order_id=order_id)], "Your order is confirmed.", "It is confirmed."
    )
    assert kept(chat.say("where is it?")) == "Your order is confirmed."
