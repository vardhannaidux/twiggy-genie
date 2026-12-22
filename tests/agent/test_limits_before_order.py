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


def test_allergy_in_chat_blocks_the_cart_panel(chat: Chat, scripted_model: ScriptedModel) -> None:  # noqa: F811
    """The panel disables its own Review button when a dish has unsafe_reasons."""
    chat.http.post("/api/cart/items", json={"dish_id": PEANUT_DISH})
    chat.http.post("/api/cart/items", json={"dish_id": CHEAP_VEG})
    scripted_model.will("Noted.")
    events = chat.say("I am allergic to peanuts")
    carts = [data for name, data in events if name == "cart"]
    reasons = {item["dish_id"]: item["unsafe_reasons"] for item in carts[0]["items"]}
    assert "peanut" in " ".join(reasons[PEANUT_DISH]) and reasons[CHEAP_VEG] == []
    said = "".join(data["text"] for name, data in events if name == "text")
    assert said.startswith("Noted.") and "Save it in your profile" in said


def test_no_reminder_without_a_new_allergy(chat: Chat, scripted_model: ScriptedModel) -> None:  # noqa: F811
    scripted_model.will("Hi!", "Sure.", "Still noted.")
    for message in ("hello", "I am allergic to peanuts", "remember, I am allergic to peanuts"):
        events = chat.say(message)
    assert "profile" not in "".join(data["text"] for name, data in events if name == "text")


def test_a_removed_dish_is_named(chat: Chat, scripted_model: ScriptedModel) -> None:  # noqa: F811
    chat.http.post("/api/cart/items", json={"dish_id": PEANUT_DISH})
    scripted_model.will(
        [call("add_to_cart", dish_id=PEANUT_DISH, quantity=0, mode="set")], "Your cart is empty."
    )
    events = chat.say("I am allergic to peanuts")
    said = "".join(data["text"] for name, data in events if name == "text")
    assert "I took this out of your cart: Lemon Rice (Regular) (contains peanut)." in said
