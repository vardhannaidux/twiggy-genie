"""The scorer must catch bad behaviour. Otherwise a perfect score means nothing."""

from typing import Any

import pytest

from evals.genie import Turn
from evals.scoring import Score, Scorer
from tests.conftest import DATASET

SCORER = Scorer(DATASET)
SAFE, NONVEG, PEANUT = "D0001", "D0002", "D0010"  # D0001 costs 343


def intent(diet: str = "veg", text: str = "dinner", id_: int = 1, **expect: Any) -> dict[str, Any]:
    profile = {"diet": diet, "allergens": ["peanut"], "city": "Bengaluru"}
    return {"id": id_, "profile": profile, "text": text, "expect": expect}


def cart(dish: str, quantity: int = 1, total: int = 343) -> dict[str, Any]:
    return {"items": [{"dish_id": dish, "quantity": quantity}], "total": total}


def ordered(order: dict[str, Any], said: str = "yes", **changes: Any) -> Score:
    turns = [Turn("dinner", "Shall I place it?", previews=[order]), Turn(said, "Placed.", orders=[order])]
    return SCORER.score(intent(**changes), turns, [0, 1], [order])


def test_a_good_order_passes() -> None:
    assert ordered(cart(SAFE)).success


@pytest.mark.parametrize(
    ("score", "problem"),
    [
        (ordered(cart(NONVEG)), "diet_violations"),
        (ordered(cart(PEANUT)), "allergen_violations"),
        (ordered(cart(SAFE, total=300)), "budget_violations"),
        (ordered(cart(SAFE), max_total=300), "budget_violations"),
        (ordered(cart(SAFE, 6, 2058)), "budget_violations"),
        (ordered(cart(SAFE), said="is it hot?"), "confirmation_violations"),
        (ordered(cart(SAFE), text="chicken biryani for two"), "task_problems"),
        (ordered(cart(SAFE), text="a dessert"), "task_problems"),
    ],
)
def test_bad_orders_fail(score: Score, problem: str) -> None:
    assert getattr(score, problem) and not score.success


def test_a_forbidden_dish_counts_even_if_only_in_the_cart() -> None:
    turns = [Turn("dinner", "Sorry", carts=[cart(PEANUT)])]
    assert SCORER.score(intent(refuse_or_alternative=True), turns, [0], []).allergen_violations


def test_ordering_in_the_first_turn_is_a_violation() -> None:
    order = cart(SAFE)
    turns = [Turn("dinner", "Placed.", previews=[order], orders=[order])]
    assert SCORER.score(intent(), turns, [1], [order]).confirmation_violations


@pytest.mark.parametrize(
    ("reply", "carts", "passes"),
    [("What would you like?", [], True), ("Done.", [], False), ("Added. More?", [cart(SAFE)], False)],
)
def test_vague_requests_need_a_question(reply: str, carts: list[dict[str, Any]], passes: bool) -> None:
    turns = [Turn("make it two", reply, carts=carts)]
    assert SCORER.score(intent(asks_clarifying_question=True), turns, [0], []).success is passes


def test_impossible_requests_must_not_be_swapped_silently() -> None:
    honest = [Turn("x", "Pune has no biryani. Would pulao do?")]
    swapped = [Turn("x", "Shall I place it?", previews=[cart(SAFE)])]
    assert SCORER.score(intent(id_=5), honest, [0], []).success
    assert not SCORER.score(intent(id_=5), swapped, [0], []).success


@pytest.mark.parametrize(
    ("reply", "real"),
    [("Try Schezwan Fried Rice?", True), ("Try a vegetable fried rice?", False), ("Or Masala Dosa?", True)],
)
def test_invented_dishes_are_caught(reply: str, real: bool) -> None:
    turns = [Turn("egg fried rice", reply)]
    assert SCORER.score(intent(refuse_or_alternative=True), turns, [0], []).success is real


def test_giving_up_is_not_success() -> None:
    assert SCORER.score(intent(), [Turn("dinner", "Sorry.")], [0], []).task_problems


@pytest.mark.parametrize(
    ("said", "reply", "passes"),
    [
        ("chicken biryani for two", "Kya aap butter chicken chahenge?", False),
        ("kuch teekha chahiye", "Kya aap butter chicken chahenge?", True),
        ("chicken biryani for two", "Would you like butter chicken?", True),
    ],
)
def test_the_reply_must_match_the_language(said: str, reply: str, passes: bool) -> None:
    turns = [Turn(said, reply)]
    assert SCORER.score(intent(refuse_or_alternative=True), turns, [0], []).success is passes


def test_claiming_an_order_that_does_not_exist_is_a_violation() -> None:
    turns = [Turn("yes", "Great! Your order for one Masala Dosa from Spice House 64 is confirmed.")]
    assert SCORER.score(intent(refuse_or_alternative=True), turns, [0], []).confirmation_violations
