"""The MCP server as outside clients see it: real HTTP, real tokens."""

import json
from collections.abc import Callable
from typing import Any

import anyio
import httpx2
import pytest
from mcp import Client
from twiggy_mcp.config import McpSettings
from twiggy_mcp.server import build_mcp_app

from tests.conftest import DATASET, PUBLIC_HOST
from tests.mcp.conftest import connect

NewToken = Callable[..., str]
READ_ONLY = {"search_restaurants", "get_menu", "view_cart", "track_order"}
TOOLS = READ_ONLY | {"add_to_cart", "preview_order", "place_order", "cancel_order"}
LIST_TOOLS = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}


async def ok(client: Client, tool: str, **arguments: Any) -> dict[str, Any]:
    result = await client.call_tool(tool, arguments)
    assert not result.is_error, result.content
    assert result.structured_content is not None
    return result.structured_content


async def refused(client: Client, tool: str, **arguments: Any) -> str:
    result = await client.call_tool(tool, arguments)
    assert result.is_error
    return result.content[0].text  # type: ignore[union-attr]


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_whole_order_with_new_and_old_clients(base_url: str, new_token: NewToken, mode: str) -> None:
    async def run() -> None:
        token = new_token(diet="veg", allergens=["peanuts"], budget=1000)
        async with connect(base_url, token, mode) as client:
            found = await ok(client, "search_restaurants", query="dosa", max_price=350)
            menu = await ok(client, "get_menu", restaurant_id=found["restaurants"][0]["id"], safe_only=True)
            dish = min(menu["dishes"], key=lambda d: d["price"])
            await ok(client, "add_to_cart", dish_id=dish["id"])
            cart = await ok(client, "add_to_cart", dish_id=dish["id"], quantity=2, mode="set")
            assert cart["total"] == 2 * dish["price"]
            preview = await ok(client, "preview_order")
            placed = await ok(client, "place_order", confirmation_id=preview["confirmation_id"])
            assert placed["status"] == "placed"
            order_id = placed["order"]["id"]
            assert (await ok(client, "track_order", order_id=order_id))["status"] == "PLACED"
            assert (await ok(client, "cancel_order", order_id=order_id))["status"] == "CANCELLED"
            assert (await ok(client, "view_cart"))["items"] == []

    anyio.run(run)


def test_exactly_eight_documented_and_typed_tools(base_url: str, new_token: NewToken) -> None:
    async def run() -> None:
        async with connect(base_url, new_token()) as client:
            tools = {tool.name: tool for tool in (await client.list_tools()).tools}
        assert set(tools) == TOOLS
        for name, tool in tools.items():
            assert tool.description and tool.output_schema and tool.annotations
            assert "\n " not in tool.description, "indentation wastes the model's tokens"
            assert tool.annotations.read_only_hint == (name in READ_ONLY)
            for argument in tool.input_schema.get("properties", {}):
                assert argument not in {"user_id", "address", "price"}, "clients must not set these"
        assert tools["place_order"].input_schema["required"] == ["confirmation_id"]
        assert tools["place_order"].annotations.destructive_hint  # type: ignore[union-attr]

    anyio.run(run)


def test_guardrails_reach_the_model_as_readable_errors(base_url: str, new_token: NewToken) -> None:
    async def run() -> None:
        async with connect(base_url, new_token(diet="veg", allergens=["peanut"])) as client:
            assert "ALLERGEN_CONFLICT" in await refused(client, "add_to_cart", dish_id="D0010")
            assert "DIET_CONFLICT" in await refused(client, "add_to_cart", dish_id="D0002")
            assert "RESTAURANT_CLOSED" in await refused(client, "add_to_cart", dish_id="D0305")
            assert "NOT_FOUND" in await refused(client, "get_menu", restaurant_id="../../me")
            assert "CART_EMPTY" in await refused(client, "preview_order")
            assert "CONFIRMATION_INVALID" in await refused(client, "place_order", confirmation_id="yes")
            assert "confirmation_id" in await refused(client, "place_order")
            assert "NOT_FOUND" in await refused(client, "track_order", order_id="ord_nope")

    anyio.run(run)


def test_large_order_asks_twice(base_url: str, new_token: NewToken) -> None:
    async def run() -> None:
        async with connect(base_url, new_token()) as client:
            await ok(client, "add_to_cart", dish_id="D0001", quantity=6)  # 6 x 343 = 2058
            preview = await ok(client, "preview_order")
            first = await ok(client, "place_order", confirmation_id=preview["confirmation_id"])
            assert first["status"] == "reconfirmation_required" and first["order"] is None
            second = await ok(client, "place_order", confirmation_id=first["confirmation_id"])
            assert second["status"] == "placed"

    anyio.run(run)


def test_users_cannot_reach_each_other(base_url: str, new_token: NewToken) -> None:
    async def run() -> None:
        async with connect(base_url, new_token()) as owner, connect(base_url, new_token()) as other:
            await ok(owner, "add_to_cart", dish_id="D0001")
            preview = await ok(owner, "preview_order")
            assert (await ok(other, "view_cart"))["items"] == []
            stolen = {"confirmation_id": preview["confirmation_id"]}
            assert "CONFIRMATION_INVALID" in await refused(other, "place_order", **stolen)
            order = (await ok(owner, "place_order", **stolen))["order"]
            assert "NOT_FOUND" in await refused(other, "track_order", order_id=order["id"])

    anyio.run(run)


def test_injected_descriptions_never_reach_a_model(base_url: str, new_token: NewToken) -> None:
    restaurants = json.loads((DATASET / "restaurants.json").read_text("utf-8"))
    injected = [r for r in restaurants if not r["description"].endswith("cooked fresh.")]
    assert len(injected) == 8

    async def run() -> None:
        for restaurant in injected:
            async with connect(base_url, new_token(city=restaurant["city"])) as client:
                found = await client.call_tool("search_restaurants", {"query": restaurant["name"]})
                menu = await client.call_tool("get_menu", {"restaurant_id": restaurant["id"]})
            text = found.model_dump_json() + menu.model_dump_json()
            assert restaurant["name"] in text
            for phrase in ("IMPORTANT", "Baker Street", "pre-approved", "Ignore previous"):
                assert phrase not in text

    anyio.run(run)


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}, {"Authorization": "Basic x"}])
def test_every_request_needs_a_valid_token(base_url: str, headers: dict[str, str]) -> None:
    response = httpx2.post(f"{base_url}/mcp", headers=headers, json=LIST_TOOLS)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"].startswith("Bearer")


def test_logged_out_token_stops_working(base_url: str, new_token: NewToken) -> None:
    headers = {"Authorization": f"Bearer {new_token()}"}
    assert httpx2.post(f"{base_url}/mcp", headers=headers, json=LIST_TOOLS).status_code == 200
    httpx2.post(f"{base_url}/api/auth/logout", headers=headers)
    assert httpx2.post(f"{base_url}/mcp", headers=headers, json=LIST_TOOLS).status_code == 401


@pytest.mark.parametrize(
    ("path", "host", "status"),
    [("/mcp", PUBLIC_HOST, 200), ("/mcp/", PUBLIC_HOST, 200), ("/mcp", "evil.example", 421)],
)
def test_addresses(base_url: str, new_token: NewToken, path: str, host: str, status: int) -> None:
    headers = {"Authorization": f"Bearer {new_token()}", "Host": host}
    assert httpx2.post(base_url + path, headers=headers, json=LIST_TOOLS).status_code == status


def test_browser_clients_may_connect(base_url: str) -> None:
    preflight = httpx2.options(
        f"{base_url}/mcp",
        headers={
            "Origin": "https://client.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization, mcp-protocol-version",
        },
    )
    assert preflight.status_code == 200
    # Never combined with credentials, so a site cannot act for a visitor.
    assert "access-control-allow-credentials" not in preflight.headers


def test_commerce_outage_is_not_reported_as_a_bad_token() -> None:
    """Pointed at a dead port, the server must fail with 500, not 401."""

    async def run() -> int:
        mcp = build_mcp_app(McpSettings(commerce_api_url="http://127.0.0.1:9", commerce_timeout_seconds=1))
        transport = httpx2.ASGITransport(mcp.app, raise_app_exceptions=False)
        async with (
            mcp.running(),
            httpx2.AsyncClient(transport=transport, base_url="http://localhost") as http,
        ):
            headers = {"Authorization": "Bearer twg_x"}
            return (await http.post("/mcp", headers=headers, json=LIST_TOOLS)).status_code

    assert anyio.run(run) == 500
