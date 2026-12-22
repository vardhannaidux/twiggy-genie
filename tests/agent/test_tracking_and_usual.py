"""Live tracking over a real connection, and Genie's memory of past orders."""

from collections.abc import Callable
from datetime import timedelta

import httpx2
import pytest
from commerce_api.api import tracking
from commerce_api.db.models import Order
from commerce_api.domain import lifecycle
from sqlalchemy import Engine, update
from sqlalchemy.orm import Session

from tests.agent.test_agent import ADD, CHEAP_VEG, FIND, PREVIEW, Chat, names
from tests.scripted_model import ScriptedModel, call

JOURNEY = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]


@pytest.fixture
def chat(base_url: str, new_token: Callable[..., str]) -> Chat:
    return Chat(base_url, new_token())


def order(chat: Chat, model: ScriptedModel) -> str:
    model.will(FIND, ADD, PREVIEW)
    chat.say("the first dish")
    chat.confirm()
    order_id: str = chat.orders()[0]["id"]
    return order_id


def follow(chat: Chat, order_id: str, on_first: Callable[[], object] = lambda: None) -> list[str]:
    """Statuses in the order pushed, until the server closes the stream."""
    seen = []
    with chat.http.stream("GET", f"/api/orders/{order_id}/events") as response:
        assert response.status_code == 200
        for line in response.iter_lines():
            if line.startswith("data: "):
                seen.append(line.split('"status":"')[1].split('"')[0])
                if len(seen) == 1:
                    on_first()
    return seen


def test_every_stage_is_pushed(
    chat: Chat, scripted_model: ScriptedModel, engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(lifecycle, "ACCEPT_AFTER", timedelta(seconds=1.5))
    monkeypatch.setattr(lifecycle, "PREPARE_AFTER", timedelta(seconds=2))
    order_id = order(chat, scripted_model)
    with Session(engine) as session, session.begin():
        session.execute(update(Order).where(Order.id == order_id).values(simulation_speed=1200))
    assert follow(chat, order_id) == JOURNEY


def test_cancelling_elsewhere_ends_the_stream(
    chat: Chat, scripted_model: ScriptedModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tracking, "CANCEL_CHECK_SECONDS", 0.2)
    order_id = order(chat, scripted_model)
    cancel = lambda: httpx2.post(  # noqa: E731
        f"{chat.http.base_url}/api/orders/{order_id}/cancel".replace("//api", "/api"),
        headers=dict(chat.http.headers),
    )
    assert follow(chat, order_id, cancel) == ["PLACED", "CANCELLED"]


def test_only_the_owner_can_follow(
    base_url: str, chat: Chat, scripted_model: ScriptedModel, new_token: Callable[..., str]
) -> None:
    url = f"{base_url}/api/orders/{order(chat, scripted_model)}/events"
    assert httpx2.get(url).status_code == 401
    assert httpx2.get(url, headers={"Authorization": f"Bearer {new_token()}"}).status_code == 404


def test_genie_knows_the_usual_and_can_add_it_at_once(chat: Chat, scripted_model: ScriptedModel) -> None:
    scripted_model.will("Hi!")
    chat.say("hello")
    assert "their usual): nothing yet" in scripted_model.prompts[0].system
    order(chat, scripted_model)
    fresh = Chat(str(chat.http.base_url), chat.http.headers["Authorization"].removeprefix("Bearer "))
    scripted_model.will([call("add_to_cart", dish_id=CHEAP_VEG)], PREVIEW)
    assert "preview" in names(fresh.say("my usual please"))
    assert '"times_ordered": 1' in scripted_model.prompts[0].system
