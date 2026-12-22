from typing import Any

import pytest
from genie_agent.gate import hide_non_swaps
from genie_agent.state import SeenDish
from genie_agent.swap import find_swap


def dish(name: str, spice: int) -> SeenDish:
    return SeenDish(name=name, spice_level=spice, veg_type="veg", jain_friendly=False, allergens=[])


DISHES = {"P": dish("Paneer Butter Masala (Large)", 2), "R": dish("Jeera Rice", 0)}
CART = [{"dish_id": id_, "name": seen.name} for id_, seen in DISHES.items()]


@pytest.mark.parametrize(
    ("text", "new_dish", "allowed"),
    [
        ("swap the paneer for something less spicy", dish("Paneer Butter Masala (Special)", 1), False),
        ("swap the paneer for something less spicy", dish("Kadai Paneer", 0), False),
        ("swap the paneer for something less spicy", dish("Chole Bhature", 2), False),
        ("swap the paneer for something less spicy", dish("Dal Makhani", 1), True),
        ("replace the rice with something else", dish("Paneer Tikka", 4), True),
        ("swap the paneer for another paneer dish", dish("Kadai Paneer", 3), True),
        ("swap the paneer for another paneer dish", dish("Paneer Butter Masala", 1), False),
        ("change it to a dosa", dish("Masala Dosa", 3), True),
        ("change it to a dosa", dish("Jeera Rice (Large)", 0), False),
        ("paneer ki jagah kuch kam teekha do", dish("Kadai Paneer", 0), False),
        ("paneer ki jagah kuch kam teekha do", dish("Dal Makhani", 1), True),
    ],
)
def test_what_counts_as_a_swap(text: str, new_dish: SeenDish, allowed: bool) -> None:
    swap = find_swap(text, CART, DISHES)
    assert swap is not None
    assert (swap.problem(new_dish) is None) is allowed


@pytest.mark.parametrize(
    "text",
    ["make it two", "change the quantity to two", "change it to 3", "swap the biryani for a dosa", "yes"],
)
def test_not_a_swap(text: str) -> None:
    assert find_swap(text, CART, DISHES) is None


def test_the_ai_sees_only_real_replacements() -> None:
    def shown(name: str, spice: int) -> dict[str, Any]:
        return {"id": name, **dish(name, spice).model_dump()}

    swap = find_swap("swap the paneer for something less spicy", CART, DISHES)
    dishes = [shown("Kadai Paneer", 0), shown("Dal Makhani", 1), shown("Chole Bhature", 4)]
    search: dict[str, Any] = {"restaurants": [{"matching_dishes": list(dishes)}], "notices": []}
    menu: dict[str, Any] = {"dishes": list(dishes), "notices": []}
    hide_non_swaps("search_restaurants", search, swap)
    hide_non_swaps("get_menu", menu, swap)
    assert [d["name"] for d in search["restaurants"][0]["matching_dishes"]] == ["Dal Makhani"]
    assert [d["name"] for d in menu["dishes"]] == ["Dal Makhani"]
    assert menu["notices"][0]["code"] == "NOT_A_SWAP"
