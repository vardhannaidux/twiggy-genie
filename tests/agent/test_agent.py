"""Genie over real HTTP, with the real MCP server and database. Only the AI is scripted.

Several tests make the AI misbehave, because the safety rules must hold without its help.
"""

import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx2
import pytest
from genie_agent import main
from genie_agent.store import Conversation
from sqlalchemy import Engine, inspect, update
from sqlalchemy.orm import Session

from tests.scripted_model import ScriptedModel, call

type Events = list[tuple[str, dict[str, Any]]]
CHEAP_VEG = "D0001"  # R001, ₹343, no allergens
FIND = [call("get_menu", restaurant_id="R001")]
ADD = [call("add_to_cart", dish_id=CHEAP_VEG)]
PREVIEW = [call("preview_order")]


class Chat:
    def __init__(self, base_url: str, token: str) -> None:
        self.http = httpx2.Client(base_url=base_url, headers={"Authorization": f"Bearer {token}"}, timeout=30)
        self.id: str | None = None

    def _events(self, path: str, body: dict[str, Any]) -> Events:
        response = self.http.post(path, json=body)
        assert response.status_code == 200, response.text
        events = []
        for block in response.text.strip().split("\n\n"):
            name, data = block.split("\n", 1)
            events.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
        self.id = events[0][1]["id"]
        return events

    def say(self, message: str) -> Events:
        return self._events("/agent/chat", {"conversation_id": self.id, "message": message})

    def confirm(self) -> Events:
        return self._events("/agent/confirm", {"conversation_id": self.id})

    def orders(self) -> list[dict[str, Any]]:
        orders: list[dict[str, Any]] = self.http.get("/api/orders").json()
        return orders


@pytest.fixture
def chat(base_url: str, new_token: Callable[..., str]) -> Chat:
    return Chat(base_url, new_token())


def test_migration_matches_the_model(base_url: str, engine: Engine) -> None:
    with engine.connect() as connection:
        columns = {
            c["name"]: c["nullable"] for c in inspect(connection).get_columns("conversations", "agent")
        }
    assert columns == {c.name: c.nullable for c in Conversation.__table__.columns}


def names(events: Events) -> list[str]:
    return [name for name, _ in events]


def text(events: Events) -> str:
    return "".join(data["text"] for name, data in events if name == "text")


def test_search_cart_preview_yes(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will(FIND, ADD, PREVIEW)
    events = chat.say("the first dish from R001")
    assert names(events) == [
        "conversation",
        *["tool_start", "tool_end"] * 2,
        "cart",
        "tool_start",
        "tool_end",
        "preview",
        "text",
        "done",
    ]
    assert "₹343" in text(events) and chat.orders() == []
    placed = chat.say("yes")
    assert "order" in names(placed) and len(chat.orders()) == 1
    assert len(scripted_model.prompts) == 3, "the AI has no part in placing the order"


def test_confirm_button_places_once(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will(FIND, ADD, PREVIEW)
    chat.say("the first dish")
    assert "order" in names(chat.confirm())
    assert "error" in names(chat.confirm())
    assert len(chat.orders()) == 1


def test_ai_is_never_given_the_order_tool_or_the_confirmation_id(
    chat: Chat, scripted_model: ScriptedModel
) -> None:
    scripted_model.will(FIND, ADD, PREVIEW, [call("place_order", confirmation_id="x")], "ok")
    events = chat.say("the first dish")
    assert "confirmation_id" not in json.dumps(events)
    blocked = chat.say("is it spicy?")
    assert [d["blocked_by_genie"] for n, d in blocked if n == "tool_end"] == [True]
    assert chat.orders() == []
    for prompt in scripted_model.prompts:
        assert "place_order" not in {tool.name for tool in prompt.tools}
        assert "confirmation_id" not in prompt.system + str(
            [m.model_dump_json() for m in prompt.messages if m.role == "tool"]
        )


def test_yes_must_be_clear_and_answer_the_preview(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will(FIND, ADD, PREVIEW, "Which size?", "Anything else?")
    chat.say("the first dish")
    chat.say("yes but is it hot?")
    chat.say("yes")  # answers "Which size?", not the preview
    assert chat.orders() == []
    assert "order" in names(chat.confirm()), "the button still works"


def test_changing_the_cart_cancels_the_preview(chat: Chat, scripted_model: ScriptedModel) -> None:
    more = [call("add_to_cart", dish_id=CHEAP_VEG, quantity=2, mode="set")]
    scripted_model.will(FIND, ADD, PREVIEW, more, "Done.")
    chat.say("the first dish")
    chat.say("make it two")
    assert "error" in names(chat.confirm()) and chat.orders() == []


def test_cart_changed_elsewhere_needs_a_new_yes(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will(FIND, ADD, PREVIEW)
    chat.say("the first dish")
    chat.http.post("/api/cart/items", json={"dish_id": CHEAP_VEG, "quantity": 1})
    again = chat.say("yes")
    assert "₹686" in text(again) and chat.orders() == []
    assert "order" in names(chat.say("yes"))


def test_large_order_needs_two(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will(FIND, [call("add_to_cart", dish_id=CHEAP_VEG, quantity=6)], PREVIEW)
    chat.say("six of the first dish")
    first = chat.say("yes")
    assert "second yes" in text(first) and chat.orders() == []
    assert "order" in names(chat.say("yes"))


def test_chat_limits_hold_when_the_ai_ignores_them(chat: Chat, scripted_model: ScriptedModel) -> None:
    search = [call("search_restaurants", query="rice", max_price=900)]
    scripted_model.will(FIND, search, ADD, PREVIEW, "It is ₹343, is that fine?", PREVIEW)
    events = chat.say("something under 300, no peanuts, I am vegetarian")
    sent = next(d["arguments"] for n, d in events if n == "tool_start" and d["name"] == "search_restaurants")
    assert (sent["max_price"], sent["diet"], sent["exclude_allergens"]) == (300, "veg", ["peanut"])
    assert "preview" not in names(events), "₹343 is over the ₹300 limit"
    assert "above the ₹300 limit" in json.dumps(scripted_model.results(), ensure_ascii=False)
    assert "preview" in names(chat.say("yes that's fine")), "the user accepted the real price"
    assert chat.orders() == []


def test_yes_to_a_higher_total_counts_before_any_preview(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will(FIND, ADD, "Ye ₹343 hai, theek hai?", PREVIEW)
    chat.say("300 ke andar kuch")
    assert "preview" in names(chat.say("haan ji, order kar do"))
    assert chat.orders() == []


def test_a_named_restaurant_is_not_replaced(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will(FIND, ADD, "There is no Spice House 7.")
    events = chat.say("order from Spice House 7, whatever they recommend")
    assert "cart" not in names(events)
    assert any(
        d["result"].get("error", {}).get("code") == "WRONG_RESTAURANT" for n, d in events if n == "tool_end"
    )
    scripted_model.will(FIND, ADD, PREVIEW)
    assert "preview" in names(chat.say("a dosa from Chaat Hub 1"))


def test_ruled_out_or_unknown_dishes_are_blocked(chat: Chat, scripted_model: ScriptedModel) -> None:
    peanut, unseen = call("add_to_cart", dish_id="D0010"), call("add_to_cart", dish_id="D0101")
    scripted_model.will(FIND, [peanut, unseen], "Sorry.")
    chat.say("no peanuts please")
    menu, blocked, unknown = scripted_model.results()
    assert "contains peanut" in json.dumps(menu["not_allowed_for_user"])
    assert blocked["error"]["code"] == "CHAT_LIMIT"
    assert unknown["error"]["code"] == "UNKNOWN_DISH"
    assert chat.http.get("/api/cart").json()["items"] == []


def test_cancelling_needs_the_users_request(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will(FIND, ADD, PREVIEW)
    chat.say("the first dish")
    chat.confirm()
    cancel = [call("cancel_order", order_id=chat.orders()[0]["id"])]
    scripted_model.will(cancel, "No.", cancel, "Cancelled.")
    chat.say("where is it?")
    assert chat.orders()[0]["status"] != "CANCELLED"
    chat.say("cancel it")
    assert chat.orders()[0]["status"] == "CANCELLED"


def test_a_looping_ai_is_stopped(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will(*[FIND] * 30)
    events = chat.say("food")
    assert names(events).count("tool_start") == 10 and "narrow it down" in text(events)


def test_busy_ai_keeps_the_conversation_usable(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will(FIND)  # then unavailable
    assert ("error", "MODEL_BUSY") in [(n, d.get("code")) for n, d in chat.say("dosa")]
    scripted_model.will("Hello again.")
    assert text(chat.say("hi")) == "Hello again."


def test_conversation_can_be_restored(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will(FIND, ADD, PREVIEW)
    chat.say("the first dish")
    saved = chat.http.get(f"/agent/conversations/{chat.id}").json()
    assert [m["role"] for m in saved["messages"]] == ["user", "assistant"]
    assert saved["preview"]["total"] == 343 and "confirmation_id" not in saved["preview"]


def test_other_users_and_strangers_are_refused(
    base_url: str, chat: Chat, new_token: Callable[..., str], scripted_model: ScriptedModel
) -> None:
    scripted_model.will(FIND, ADD, PREVIEW)
    chat.say("the first dish")
    other = {"Authorization": f"Bearer {new_token()}"}
    body = {"conversation_id": chat.id, "message": "yes"}
    for path in ("/agent/chat", "/agent/confirm"):
        assert httpx2.post(base_url + path, headers=other, json=body).status_code == 404
        assert httpx2.post(base_url + path, json=body).status_code == 401
    assert httpx2.get(f"{base_url}/agent/conversations/{chat.id}", headers=other).status_code == 404
    assert chat.orders() == []


def test_two_confirms_at_once_order_once(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will(FIND, ADD, PREVIEW)
    chat.say("the first dish")
    body = {"conversation_id": chat.id}
    with ThreadPoolExecutor(5) as pool:
        codes = list(pool.map(lambda _: chat.http.post("/agent/confirm", json=body).status_code, range(5)))
    assert set(codes) <= {200, 409} and len(chat.orders()) == 1


def test_expired_preview_is_shown_again(chat: Chat, scripted_model: ScriptedModel, engine: Engine) -> None:
    scripted_model.will(FIND, ADD, PREVIEW)
    chat.say("the first dish")
    with Session(engine) as session, session.begin():
        conversation = session.get(Conversation, chat.id)
        assert conversation is not None
        pending = conversation.state["pending"] | {"confirmation_id": "gone"}
        session.execute(
            update(Conversation)
            .where(Conversation.id == conversation.id)
            .values(state=conversation.state | {"pending": pending})
        )
    assert "new one" in text(chat.say("yes")) and chat.orders() == []
    assert "order" in names(chat.say("yes"))


def test_a_slow_answer_keeps_the_connection_alive(
    chat: Chat, scripted_model: ScriptedModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(main, "HEARTBEAT_SECONDS", 0.1)
    monkeypatch.setattr(scripted_model, "thinking_seconds", 0.5)
    scripted_model.will("Hi!")
    body = chat.http.post("/agent/chat", json={"message": "hello"}).text
    assert ": still here\n\n" in body and "Hi!" in body and "event: done" in body
