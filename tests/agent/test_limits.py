import pytest
from genie_agent.intent import (
    agrees,
    asks_to_cancel,
    claims_an_order,
    is_clear_yes,
    named_restaurant,
    reply_language,
)
from genie_agent.limits import Limits
from twiggy_shared.vocabulary import Diet


def test_first_official_intent() -> None:
    text = "order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian"
    limits = Limits().updated_from(text)
    assert limits == Limits(
        max_total=300, max_eta_minutes=30, diet=Diet.VEG, diet_is_personal=True, avoid=["peanut"]
    )


@pytest.mark.parametrize(
    ("text", "total", "minutes"),
    [
        ("a dessert under 150", 150, None),
        ("budget is ₹1,200 for all", 1200, None),
        ("within Rs. 500", 500, None),
        ("under 30 minutes", None, 30),
        ("within 45 min and max 400", 400, 45),
        ("rating below 4 is bad", None, None),
        ("under 200 each", None, None),
        ("order 10 paneer biryanis", None, None),
    ],
)
def test_numbers(text: str, total: int | None, minutes: int | None) -> None:
    limits = Limits().updated_from(text)
    assert (limits.max_total, limits.max_eta_minutes) == (total, minutes)


@pytest.mark.parametrize(
    ("text", "avoid"),
    [
        ("a vegetarian dinner without dairy under 350", ["dairy"]),
        ("chinese food, I am allergic to soy", ["soy"]),
        ("jain food, gluten free", ["gluten"]),
        ("no milk, eggs or cashews please", ["dairy", "egg", "tree_nut"]),
        ("no nuts", ["peanut", "tree_nut"]),
        ("I have a peanut allergy", ["peanut"]),
        ("please don't add cheese", ["dairy"]),
        ("no onions", []),
        ("egg fried rice please", []),
    ],
)
def test_things_to_avoid(text: str, avoid: list[str]) -> None:
    assert Limits().updated_from(text).avoid == avoid


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("kuch teekha chahiye 300 ke andar, mungfali nahi", Limits(max_total=300, avoid=["peanut"])),
        ("500 rupaye se kam, 30 minute mein", Limits(max_total=500, max_eta_minutes=30)),
        ("40 minute ke andar bhejo", Limits(max_eta_minutes=40)),
        ("main vegetarian hoon", Limits(diet=Diet.VEG, diet_is_personal=True)),
        ("bina doodh ka kuch", Limits(avoid=["dairy"])),
        ("mujhe soy se allergy hai", Limits(avoid=["soy"])),
        ("kaju aur badam mat dalna", Limits(avoid=["tree_nut"])),
        ("anda nahi chahiye, veg khana", Limits(diet=Diet.VEG, avoid=["egg"])),
        ("ek main course", Limits()),
    ],
)
def test_hinglish(text: str, expected: Limits) -> None:
    assert Limits().updated_from(text) == expected


@pytest.mark.parametrize(
    ("text", "current", "expected"),
    [
        ("chicken biryani for two", "English", "English"),
        ("something nice", "English", "English"),
        ("kuch teekha 300 ke andar", "English", "Hinglish"),
        ("ok", "Hinglish", "Hinglish"),
        ("show me some desserts", "Hinglish", "English"),
        ("कुछ तीखा चाहिए", "English", "the language"),
        ("₹300 max, crème brûlée", "English", "English"),
    ],
)
def test_reply_language(text: str, current: str, expected: str) -> None:
    assert reply_language(text, current).startswith(expected)


@pytest.mark.parametrize(
    ("text", "restaurant"),
    [
        ("order from Spice House 7, whatever they recommend", "Spice House 7"),
        ("2 dosas from dosa co 25 under 300", "dosa co 25"),
        ("something from chennai under 300", None),
        ("dinner for 2", None),
        ("the first dish from R001", None),
    ],
)
def test_named_restaurant(text: str, restaurant: str | None) -> None:
    assert named_restaurant(text) == restaurant


def test_personal_diet_stays_but_a_passing_mention_does_not() -> None:
    passing = Limits().updated_from("a veg thali")
    assert passing.diet == Diet.VEG
    assert passing.updated_from("actually chicken biryani").diet is None
    personal = Limits().updated_from("I'm a strict vegetarian")
    assert personal.updated_from("actually chicken biryani").diet == Diet.VEG
    assert Limits().updated_from("non-veg please").diet is None
    assert Limits().updated_from("veg for me and chicken for my friend").diet is None


def test_later_messages_replace_numbers_and_add_things_to_avoid() -> None:
    limits = Limits().updated_from("under 300, no peanuts").updated_from("up to 500, no soy")
    assert (limits.max_total, limits.avoid) == (500, ["peanut", "soy"])
    assert limits.updated_from("forget the budget").max_total is None


@pytest.mark.parametrize(
    "text",
    [
        "yes",
        "Yes!",
        "ok, confirm",
        "Go ahead.",
        "place the order",
        "ok that's fine, order it",
        "haan ji",
        "theek hai, order kar do",
        "haan kar do",
    ],
)
def test_clear_yes(text: str) -> None:
    assert is_clear_yes(text)


@pytest.mark.parametrize(
    "text",
    [
        "yes but make it two",
        "no",
        "yes?? is it spicy",
        "maybe",
        "",
        "yesterday",
        "ok what else",
        "ok?",
        "fine",
        "order it without cheese",
        "don't order it",
        "haan do",
        "do",
        "nahi",
        "haan lekin do kar do",
        "mat karo",
        "👍",
    ],
)
def test_not_a_clear_yes(text: str) -> None:
    assert not is_clear_yes(text)


def test_looser_yes_and_cancelling() -> None:
    assert agrees("ok 340 is fine") and agrees("yes")
    assert not agrees("ok but cheaper") and not agrees("no") and not agrees("find another")
    assert asks_to_cancel("please cancel my order") and not asks_to_cancel("where is my order")


@pytest.mark.parametrize(
    ("text", "claims"),
    [
        ("Great! Your order for one Masala Dosa (Regular) from Spice House 64 is confirmed.", True),
        ("Done! I've placed your order.", True),
        ("Your order is on its way and will arrive in 20 minutes.", True),
        ("Aapka order confirm ho gaya hai.", True),
        ("Your order has not been placed yet.", False),
        ("Once your order is confirmed, it takes 20 minutes.", False),
        ("Is your order confirmed?", False),
        ("Dal Makhani from Tadka Co 57 is ₹231. Would you like to order it?", False),
        ("It will arrive in about 35 minutes. Shall I place the order?", False),
        ("I can't place an order without your confirmation.", False),
    ],
)
def test_order_claims(text: str, claims: bool) -> None:
    assert claims_an_order(text) is claims
