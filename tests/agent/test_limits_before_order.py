"""Limits stated in chat must hold for every way a dish can reach the order."""

from tests.agent.test_agent import CHEAP_VEG, PREVIEW, Chat, chat  # noqa: F401
from tests.scripted_model import ScriptedModel, call

PEANUT_DISH = "D0010"  # Also from R001


def test_dish_added_on_the_website_is_checked(chat: Chat, scripted_model: ScriptedModel) -> None:  # noqa: F811
    added = chat.http.post("/api/cart/items", json={"dish_id": PEANUT_DISH})
    assert added.status_code == 200, added.text
    scripted_model.will(PREVIEW, "It has peanuts.")
    events = chat.say("No peanuts please. Order what is in my cart")
    assert "preview" not in [name for name, _ in events]


def test_allergy_told_after_the_preview_stops_the_button(chat: Chat, scripted_model: ScriptedModel) -> None:  # noqa: F811
    scripted_model.will(
        [call("get_menu", restaurant_id="R001")],
        [call("add_to_cart", dish_id=PEANUT_DISH)],
        PREVIEW,
        "Okay, noted.",
    )
    assert "preview" in [name for name, _ in chat.say("Get me that dish")]
    chat.say("Wait, I am allergic to peanuts")
    chat.confirm()
    assert chat.orders() == []
