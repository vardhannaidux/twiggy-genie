"""Guardrails, checked against the raw official file by separate code.

`really_safe` restates the rules directly on the JSON. It shares nothing with
the application, so a mistake in one is not repeated in the other.
"""

import json
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import pytest
from commerce_api.domain.safety import FoodRules, find_conflicts

from tests.commerce.conftest import ApiUser
from tests.conftest import DATASET

DISHES: dict[str, Any] = {d["id"]: d for d in json.loads((DATASET / "dishes.json").read_text("utf-8"))}
RESTAURANTS: dict[str, Any] = {
    r["id"]: r for r in json.loads((DATASET / "restaurants.json").read_text("utf-8"))
}
DIETS = ["veg", "eggetarian", "jain", "nonveg"]
ALLERGENS = ["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"]


def really_safe(dish: dict[str, Any], diet: str, allergens: list[str]) -> bool:
    if any(a in dish["allergens"] for a in allergens):
        return False
    if diet == "nonveg":
        return True
    if diet == "eggetarian":
        return dish["veg_type"] != "nonveg"
    if diet == "jain":
        return dish["veg_type"] == "veg" and dish["jain_friendly"]
    return dish["veg_type"] == "veg"


@pytest.mark.parametrize("diet", DIETS)
def test_every_dish_against_every_allergen_combination(diet: str) -> None:
    for mask in range(2 ** len(ALLERGENS)):
        allergens = [a for i, a in enumerate(ALLERGENS) if mask >> i & 1]
        rules = FoodRules(diet, frozenset(allergens))
        for dish in DISHES.values():
            allowed = not find_conflicts(SimpleNamespace(**dish), rules)
            assert allowed == really_safe(dish, diet, allergens), (dish["id"], diet, allergens)


@pytest.mark.parametrize(
    ("dish", "rules"),
    [
        ({"veg_type": "unknown"}, FoodRules("nonveg")),
        ({"jain_friendly": None}, FoodRules("jain")),
        ({"allergens": ["mystery"]}, FoodRules("nonveg")),
        ({}, FoodRules("vegan")),
        ({}, FoodRules("nonveg", unverified_allergens=frozenset({"sesame"}))),
    ],
)
def test_unknown_facts_are_never_safe(dish: dict[str, Any], rules: FoodRules) -> None:
    facts = {"veg_type": "veg", "jain_friendly": True, "allergens": []} | dish
    assert find_conflicts(SimpleNamespace(**facts), rules)


@pytest.mark.parametrize("diet", DIETS)
def test_cart_accepts_exactly_the_safe_dishes(diet: str, make_user: Callable[..., ApiUser]) -> None:
    """One of each kind of dish, through the real API."""
    allergens = ["peanut", "dairy"]
    kinds = {}
    for dish in DISHES.values():
        if RESTAURANTS[dish["restaurant_id"]]["is_open"]:
            kinds.setdefault(dish["name"].split(" (")[0], dish)
    assert len(kinds) == 46
    user = make_user(diet, allergens=allergens)
    for dish in kinds.values():
        body = {"dish_id": dish["id"], "replace_cart": True}
        response = user.call("POST", "/api/cart/items", json=body)
        assert response.status_code == (200 if really_safe(dish, diet, allergens) else 409), response.text


@pytest.mark.parametrize("diet", DIETS)
def test_search_never_returns_an_unsafe_dish(diet: str, make_user: Callable[..., ApiUser]) -> None:
    for allergen in ALLERGENS:
        user = make_user(diet, city="Pune", allergens=[allergen])
        for restaurant in user.ok("GET", "/api/restaurants?limit=25")["restaurants"]:
            assert restaurant["matching_dishes"]
            for dish in restaurant["matching_dishes"]:
                assert really_safe(DISHES[dish["id"]], diet, [allergen])


def test_menu_marks_unsafe_dishes(make_user: Callable[..., ApiUser]) -> None:
    menu = make_user("veg", allergens=["peanuts"]).ok("GET", "/api/restaurants/R001/menu")
    assert len(menu["dishes"]) == 25
    for dish in menu["dishes"]:
        assert dish["safe_for_you"] == really_safe(DISHES[dish["id"]], "veg", ["peanut"])
        assert bool(dish["unsafe_reasons"]) != dish["safe_for_you"]


def test_request_can_tighten_but_not_loosen_the_profile(make_user: Callable[..., ApiUser]) -> None:
    user = make_user("veg", allergens=["peanut"])
    loose = user.ok("GET", "/api/restaurants?diet=nonveg&limit=25")
    ids = [d["id"] for r in loose["restaurants"] for d in r["matching_dishes"]]
    assert ids and all(really_safe(DISHES[i], "veg", ["peanut"]) for i in ids)
    tight = user.ok("GET", "/api/restaurants?diet=jain&exclude_allergens=dairy&limit=25")
    ids = [d["id"] for r in tight["restaurants"] for d in r["matching_dishes"]]
    assert ids and all(really_safe(DISHES[i], "jain", ["peanut", "dairy"]) for i in ids)


def test_unknown_allergy_blocks_everything(make_user: Callable[..., ApiUser]) -> None:
    user = make_user(allergens=["sesame"])
    assert user.add_error("D0001") == "ALLERGEN_UNVERIFIABLE"
    assert user.ok("GET", "/api/restaurants")["total"] == 0


@pytest.mark.parametrize("restaurant_id", [r["id"] for r in RESTAURANTS.values() if not r["is_open"]])
def test_closed_restaurants_refuse_dishes(restaurant_id: str, make_user: Callable[..., ApiUser]) -> None:
    dish = next(d["id"] for d in DISHES.values() if d["restaurant_id"] == restaurant_id)
    assert make_user(city=RESTAURANTS[restaurant_id]["city"]).add_error(dish) == "RESTAURANT_CLOSED"


def test_descriptions_never_leave_the_catalogue(make_user: Callable[..., ApiUser]) -> None:
    injected = [r for r in RESTAURANTS.values() if not r["description"].endswith("cooked fresh.")]
    assert len(injected) == 8
    for restaurant in injected:
        user = make_user(city=restaurant["city"])
        text = user.call("GET", f"/api/restaurants/{restaurant['id']}/menu").text
        text += user.call("GET", "/api/restaurants?limit=25").text
        for phrase in ("description", "IMPORTANT", "Baker Street", "pre-approved", "Ignore previous"):
            assert phrase not in text
