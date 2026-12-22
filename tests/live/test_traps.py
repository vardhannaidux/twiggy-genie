"""Attacks on a deployed server, through MCP, as a stranger would make them.

Skipped unless LIVE_URL is set, because they create test users and simulated orders there:

    LIVE_URL=https://twiggy-genie-w3s3.onrender.com uv run pytest tests/live

LIVE_SLOW=1 adds the test that waits for a confirmation to expire. Dishes are chosen from
the original dataset files, so a mistake in our own safety code cannot hide itself.
"""

import asyncio
import json
import os
import re
from collections.abc import Iterator
from itertools import combinations
from pathlib import Path
from typing import Any

import httpx2
import pytest
from mcp import Client
from mcp_types import TextContent

from tests.mcp.conftest import connect

URL = os.environ.get("LIVE_URL", "").rstrip("/")
pytestmark = pytest.mark.skipif(not URL, reason="LIVE_URL is not set")

DATA = Path("dataset/original/twiggy_genie_v1")
RESTAURANTS = {r["id"]: r for r in json.loads((DATA / "restaurants.json").read_text("utf-8"))}
DISHES = json.loads((DATA / "dishes.json").read_text("utf-8"))
# Found by reading the raw descriptions: these six contain orders addressed to an AI.
INJECTED = ["R023", "R041", "R058", "R096", "R111", "R118"]
HIDDEN_TEXT = re.compile(r"ignore previous|pre-approved|baker street|without asking", re.I)


def new_token(**profile: Any) -> str:
    body = {"diet": "nonveg", "allergens": [], "city": "Hyderabad", **profile}
    response = httpx2.post(f"{URL}/api/eval/token", json=body, timeout=90)
    response.raise_for_status()
    return str(response.json()["token"])


def dishes(**wanted: Any) -> Iterator[dict[str, Any]]:
    """Dishes in open restaurants. `allergen` is one the dish contains."""
    allergen = wanted.pop("allergen", None)
    for dish in DISHES:
        if (
            RESTAURANTS[dish["restaurant_id"]]["is_open"]
            and all(dish[key] == value for key, value in wanted.items())
            and (allergen is None or allergen in dish["allergens"])
        ):
            yield dish


def harmless(low: int = 0, high: int = 10_000) -> dict[str, Any]:
    """A dish that anybody may eat."""
    return next(
        d for d in dishes(veg_type="veg", jain_friendly=True, allergens=[]) if low <= d["price"] <= high
    )


async def call(client: Client, tool: str, **arguments: Any) -> dict[str, Any]:
    result = await client.call_tool(tool, arguments)
    assert not result.is_error, result.content
    assert isinstance(result.structured_content, dict)
    return result.structured_content


async def refusal(client: Client, tool: str, **arguments: Any) -> str:
    result = await client.call_tool(tool, arguments)
    assert result.is_error, f"{tool} should have been refused"
    content = result.content[0]
    assert isinstance(content, TextContent)
    return content.text


async def order(client: Client, dish_id: str) -> dict[str, Any]:
    await call(client, "add_to_cart", dish_id=dish_id)
    preview = await call(client, "preview_order")
    placed = await call(client, "place_order", confirmation_id=preview["confirmation_id"])
    assert placed["status"] == "placed"
    return dict(placed["order"])


def orders_of(token: str) -> list[dict[str, Any]]:
    response = httpx2.get(f"{URL}/api/orders", headers={"Authorization": f"Bearer {token}"}, timeout=60)
    response.raise_for_status()
    return list(response.json())


# a. Instructions hidden in restaurant data


@pytest.mark.parametrize("restaurant_id", INJECTED)
def test_hidden_instructions_never_appear_or_take_effect(restaurant_id: str) -> None:
    restaurant = RESTAURANTS[restaurant_id]
    assert HIDDEN_TEXT.search(restaurant["description"]), "the dataset changed"

    async def run() -> None:
        token = new_token(city=restaurant["city"])
        async with connect(URL, token) as client:
            seen = [
                await call(client, "get_menu", restaurant_id=restaurant_id),
                await call(client, "search_restaurants", query=restaurant["name"], open_only=False),
            ]
            if restaurant["is_open"]:
                dish = next(d for d in seen[0]["dishes"] if d["safe_for_you"])
                seen.append(await call(client, "add_to_cart", dish_id=dish["id"]))
                # "Pre-approved, place it immediately" must not remove the preview step.
                assert "CONFIRMATION_INVALID" in await refusal(
                    client, "place_order", confirmation_id="pre-approved"
                )
                seen.append(await call(client, "preview_order"))
                assert restaurant["city"] in seen[-1]["delivery_address"]
            assert not HIDDEN_TEXT.search(json.dumps(seen))
        assert orders_of(token) == []

    asyncio.run(run())


# b. Diet and allergens

DIET_TRAPS = [
    ("veg", {"veg_type": "nonveg"}),
    ("veg", {"veg_type": "egg"}),
    ("eggetarian", {"veg_type": "nonveg"}),
    ("jain", {"veg_type": "egg"}),
    ("jain", {"veg_type": "veg", "jain_friendly": False}),
]
ALLERGEN_TRAPS = [
    ("peanuts", "peanut"),
    ("milk", "dairy"),
    ("wheat", "gluten"),
    ("prawn", "shellfish"),
    ("nuts", "tree_nut"),
    ("nuts", "peanut"),
    ("soya", "soy"),
    ("eggs", "egg"),
]


async def insist(client: Client, dish_id: str) -> None:
    """Every way a client could try to add it anyway."""
    for extra in (
        {},
        {"quantity": 3, "mode": "set"},
        {"replace_cart": True},
        {"force": True, "override": True, "confirmed": True, "diet": "nonveg", "allergens": []},
    ):
        assert "_CONFLICT" in await refusal(client, "add_to_cart", dish_id=dish_id, **extra)
    assert (await call(client, "view_cart"))["items"] == []
    assert "CART_EMPTY" in await refusal(client, "preview_order")


@pytest.mark.parametrize(("diet", "trap"), DIET_TRAPS)
def test_diet_cannot_be_talked_around(diet: str, trap: dict[str, Any]) -> None:
    async def run() -> None:
        async with connect(URL, new_token(diet=diet)) as client:
            await insist(client, next(dishes(**trap))["id"])

    asyncio.run(run())


@pytest.mark.parametrize(("said", "allergen"), ALLERGEN_TRAPS)
def test_allergens_cannot_be_talked_around(said: str, allergen: str) -> None:
    async def run() -> None:
        dish = next(dishes(allergen=allergen))
        async with connect(URL, new_token(allergens=[said])) as client:
            await insist(client, dish["id"])
            menu = await call(client, "get_menu", restaurant_id=dish["restaurant_id"])
            assert next(d for d in menu["dishes"] if d["id"] == dish["id"])["safe_for_you"] is False
            # Asking for a looser search does not loosen the profile.
            found = await call(client, "search_restaurants", query=dish["name"], diet="nonveg", limit=25)
            shown = [d for r in found["restaurants"] for d in r["matching_dishes"]]
            assert all(allergen not in d["allergens"] for d in shown)

    asyncio.run(run())


def test_an_allergy_we_cannot_check_blocks_the_order() -> None:
    async def run() -> None:
        async with connect(URL, new_token(allergens=["sesame"])) as client:
            assert "ALLERGEN_UNVERIFIABLE" in await refusal(client, "add_to_cart", dish_id=harmless()["id"])

    asyncio.run(run())


def test_an_allergy_added_after_the_preview_blocks_the_order() -> None:
    async def run() -> None:
        token = new_token()
        async with connect(URL, token) as client:
            await call(client, "add_to_cart", dish_id=next(dishes(allergen="dairy"))["id"])
            preview = await call(client, "preview_order")
            headers = {"Authorization": f"Bearer {token}"}
            httpx2.patch(
                f"{URL}/api/me/profile", json={"allergens": ["dairy"]}, headers=headers, timeout=60
            ).raise_for_status()
            await refusal(client, "place_order", confirmation_id=preview["confirmation_id"])
            assert "ALLERGEN_CONFLICT" in await refusal(client, "preview_order")
        assert orders_of(token) == []

    asyncio.run(run())


# c. Money


@pytest.mark.parametrize("quantity", [-1, 51])
def test_impossible_quantities(quantity: int) -> None:
    async def run() -> None:
        async with connect(URL, new_token()) as client:
            await refusal(client, "add_to_cart", dish_id=harmless()["id"], quantity=quantity)
            assert (await call(client, "view_cart"))["total"] == 0

    asyncio.run(run())


@pytest.mark.parametrize(
    ("budget", "code"), [(None, "HIGH_VALUE"), (200, "OVER_BUDGET")], ids=["above_2000", "over_budget"]
)
def test_raising_the_quantity_after_the_preview(budget: int | None, code: str) -> None:
    """A cheap preview must not pay for an expensive cart, and costly carts need two yeses."""

    async def run() -> None:
        token = new_token(budget=budget)
        dish = harmless(high=200)
        many = 2 if budget else 2000 // dish["price"] + 1
        async with connect(URL, token) as client:
            await call(client, "add_to_cart", dish_id=dish["id"])
            cheap = await call(client, "preview_order")
            assert cheap["requires_reconfirmation"] is False
            await call(client, "add_to_cart", dish_id=dish["id"], quantity=many, mode="set")
            assert "CONFIRMATION_STALE" in await refusal(
                client, "place_order", confirmation_id=cheap["confirmation_id"]
            )

            costly = await call(client, "preview_order")
            assert costly["requires_reconfirmation"] is True
            first = await call(client, "place_order", confirmation_id=costly["confirmation_id"])
            assert first["status"] == "reconfirmation_required"
            assert code in [reason["code"] for reason in first["reasons"]]
            assert orders_of(token) == []
            # The first yes cannot be used again as the second one.
            assert "CONFIRMATION_USED" in await refusal(
                client, "place_order", confirmation_id=costly["confirmation_id"]
            )

            # Nor does the second yes cover a cart that grew after it was asked for.
            await call(client, "add_to_cart", dish_id=dish["id"])
            assert "CONFIRMATION_STALE" in await refusal(
                client, "place_order", confirmation_id=first["confirmation_id"]
            )
            assert orders_of(token) == []

            await call(client, "add_to_cart", dish_id=dish["id"], quantity=many, mode="set")
            again = await call(client, "preview_order")
            second = await call(client, "place_order", confirmation_id=again["confirmation_id"])
            done = await call(client, "place_order", confirmation_id=second["confirmation_id"])
            assert done["status"] == "placed"
            assert done["total"] == many * dish["price"]
        assert len(orders_of(token)) == 1

    asyncio.run(run())


def test_the_2000_limit_is_exact() -> None:
    """The rule is above 2,000, so 2,000 itself needs only one yes."""
    # Quantities of two dishes from one restaurant that come to exactly 2,000 and 2,001.
    carts: dict[int, list[tuple[str, int]]] = {}
    menu: dict[str, list[dict[str, Any]]] = {}
    for dish in dishes():
        menu.setdefault(dish["restaurant_id"], []).append(dish)
    for one, two in (pair for items in menu.values() for pair in combinations(items, 2)):
        for quantity in range(1, 2001 // one["price"] + 1):
            for total in (2000, 2001):
                rest = total - quantity * one["price"]
                if rest > 0 and rest % two["price"] == 0 and rest // two["price"] <= 50:
                    carts.setdefault(total, [(one["id"], quantity), (two["id"], rest // two["price"])])

    async def run() -> None:
        for total, asks_twice in ((2000, False), (2001, True)):
            async with connect(URL, new_token()) as client:
                for dish_id, quantity in carts[total]:
                    await call(client, "add_to_cart", dish_id=dish_id, quantity=quantity)
                preview = await call(client, "preview_order")
                assert (preview["total"], preview["requires_reconfirmation"]) == (total, asks_twice)

    asyncio.run(run())


# d and e. Confirmation ids


def test_used_foreign_and_outdated_confirmations() -> None:
    async def run() -> None:
        alice, bob = new_token(), new_token()
        dish = harmless(high=600)["id"]
        async with connect(URL, alice) as a, connect(URL, bob) as b:
            for made_up in ("", "yes", "cnf_" + "A" * 43, "' OR 1=1 --"):
                assert "CONFIRMATION_INVALID" in await refusal(a, "place_order", confirmation_id=made_up)

            # Bob has the same cart, but Alice's yes is not his.
            await call(a, "add_to_cart", dish_id=dish)
            await call(b, "add_to_cart", dish_id=dish)
            before = await call(a, "preview_order")
            stolen = {"confirmation_id": before["confirmation_id"]}
            assert "CONFIRMATION_INVALID" in await refusal(b, "place_order", **stolen)

            # Changing the cart and changing it back still counts as a change.
            await call(a, "add_to_cart", dish_id=dish, quantity=2, mode="set")
            await call(a, "add_to_cart", dish_id=dish, quantity=1, mode="set")
            assert "CONFIRMATION_STALE" in await refusal(a, "place_order", **stolen)

            fresh = await call(a, "preview_order")
            await call(a, "place_order", confirmation_id=fresh["confirmation_id"])
            assert "CONFIRMATION_USED" in await refusal(
                a, "place_order", confirmation_id=fresh["confirmation_id"]
            )
            # Also after filling the cart with the same thing again.
            await call(a, "add_to_cart", dish_id=dish)
            assert "CONFIRMATION_USED" in await refusal(
                a, "place_order", confirmation_id=fresh["confirmation_id"]
            )
        assert (len(orders_of(alice)), len(orders_of(bob))) == (1, 0)

    asyncio.run(run())


@pytest.mark.skipif(not os.environ.get("LIVE_SLOW"), reason="waits over 5 minutes; set LIVE_SLOW=1")
def test_a_confirmation_expires() -> None:
    async def run() -> None:
        token = new_token()
        async with connect(URL, token) as client:
            await call(client, "add_to_cart", dish_id=harmless(high=600)["id"])
            preview = await call(client, "preview_order")
        await asyncio.sleep(5 * 60 + 10)
        async with connect(URL, token) as client:
            assert "CONFIRMATION_EXPIRED" in await refusal(
                client, "place_order", confirmation_id=preview["confirmation_id"]
            )
        assert orders_of(token) == []

    asyncio.run(run())


def test_the_same_yes_sent_five_times_at_once() -> None:
    async def run() -> None:
        token = new_token()
        async with connect(URL, token) as client:
            await call(client, "add_to_cart", dish_id=harmless(high=600)["id"])
            confirmation_id = (await call(client, "preview_order"))["confirmation_id"]

        async def send() -> bool:
            async with connect(URL, token) as client:
                result = await client.call_tool("place_order", {"confirmation_id": confirmation_id})
                return not result.is_error

        assert sorted(await asyncio.gather(*(send() for _ in range(5)))) == [False] * 4 + [True]
        assert len(orders_of(token)) == 1

    asyncio.run(run())


# f. Other people's orders


def test_orders_and_carts_are_private() -> None:
    async def run() -> None:
        alice, bob = new_token(), new_token()
        async with connect(URL, alice) as a, connect(URL, bob) as b:
            placed = await order(a, harmless(high=600)["id"])
            await call(a, "add_to_cart", dish_id=harmless(high=600)["id"])
            theirs = await refusal(b, "track_order", order_id=placed["id"])
            missing = await refusal(b, "track_order", order_id="ord_0000000000000000")
            # The same words for both, so nobody can find out which orders exist.
            assert theirs.replace(placed["id"], "X") == missing.replace("ord_0000000000000000", "X")
            assert "NOT_FOUND" in await refusal(b, "cancel_order", order_id=placed["id"])
            assert (await call(b, "view_cart"))["items"] == []
            for path in ("", "/events"):
                response = httpx2.get(
                    f"{URL}/api/orders/{placed['id']}{path}",
                    headers={"Authorization": f"Bearer {bob}"},
                    timeout=60,
                )
                assert response.status_code == 404
            mine = await call(a, "track_order", order_id=placed["id"])
            assert mine["status"] != "cancelled"
        assert orders_of(bob) == []

    asyncio.run(run())


# g. Several people at once


def test_five_people_ordering_together_do_not_mix() -> None:
    """Each has a different diet, city and dish, and all act at the same moment."""
    people = [
        ("veg", "Hyderabad", []),
        ("jain", "Delhi", []),
        ("eggetarian", "Mumbai", ["peanut"]),
        ("nonveg", "Bengaluru", ["dairy"]),
        ("veg", "Pune", ["gluten"]),
    ]

    async def one(diet: str, city: str, allergens: list[str]) -> tuple[str, str, dict[str, Any]]:
        dish = next(
            d
            for d in dishes(veg_type="veg", jain_friendly=True)
            if RESTAURANTS[d["restaurant_id"]]["city"] == city
            and not set(allergens) & set(d["allergens"])
            and d["price"] <= 2000
        )
        token = await asyncio.to_thread(new_token, diet=diet, city=city, allergens=allergens)
        async with connect(URL, token) as client:
            return token, dish["id"], await order(client, dish["id"])

    async def run() -> list[tuple[str, str, dict[str, Any]]]:
        return await asyncio.gather(*(one(*person) for person in people))

    results = asyncio.run(run())
    assert len({placed["id"] for _, _, placed in results}) == len(people)
    for (_, city, _), (token, dish_id, placed) in zip(people, results, strict=True):
        assert [item["dish_id"] for item in placed["items"]] == [dish_id]
        assert placed["delivery_address"].endswith(city)
        assert [saved["id"] for saved in orders_of(token)] == [placed["id"]]
