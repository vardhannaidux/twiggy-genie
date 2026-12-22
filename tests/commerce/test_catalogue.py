import re
from collections.abc import Callable
from datetime import UTC, datetime, time

import pytest
from commerce_api.domain.delivery import CITY_CENTRES, Point, distance_km, eta_minutes, within_hours

from tests.commerce.conftest import ApiUser, Clock

MakeUser = Callable[..., ApiUser]


def test_distance_and_eta() -> None:
    delhi_to_mumbai = distance_km(CITY_CENTRES["Delhi"], CITY_CENTRES["Mumbai"])
    assert 1140 < delhi_to_mumbai < 1160  # known to be about 1,150 km
    assert distance_km(Point(1, 1), Point(1, 1)) == 0
    # 5 km x 1.3 = 6.5 km at 25 km/h = 15.6, rounded up to 16. The slowest dish counts.
    assert eta_minutes([10, 25], 5) == 25 + 16


@pytest.mark.parametrize(
    ("opens", "closes", "utc", "expected"),
    [
        ("10:00", "23:00", "04:29", False),  # 09:59 IST
        ("10:00", "23:00", "04:30", True),  # 10:00 IST
        ("10:00", "23:00", "17:30", False),  # 23:00 IST
        ("18:00", "02:00", "20:00", True),  # 01:30 IST, after midnight
        ("18:00", "02:00", "20:30", False),  # 02:00 IST
        ("18:00", "02:00", "07:30", False),  # 13:00 IST
    ],
)
def test_opening_hours(opens: str, closes: str, utc: str, expected: bool) -> None:
    now = datetime.combine(datetime.now(UTC), time.fromisoformat(utc), UTC)
    assert within_hours(time.fromisoformat(opens), time.fromisoformat(closes), now) == expected


def test_official_intent_1(make_user: MakeUser) -> None:
    user = make_user("veg", allergens=["peanut"])
    url = "/api/restaurants?min_spice=3&max_price=300&max_eta_minutes=30&limit=25"
    found = user.ok("GET", url)["restaurants"]
    assert found
    for restaurant in found:
        assert restaurant["is_open"] and restaurant["city"] == "Bengaluru"
        for dish in restaurant["matching_dishes"]:
            assert dish["spice_level"] >= 3 and dish["price"] <= 300 and dish["eta_minutes"] <= 30


def test_search_explains_what_it_hid(make_user: MakeUser) -> None:
    result = make_user("veg", city="Pune", allergens=["soy"]).ok("GET", "/api/restaurants?cuisine=chinese")
    assert result["total"] == 0 and result["hidden_unsafe_dishes"] == 125
    assert "contains soy" in result["hidden_reasons"]


def test_missing_restaurant_suggests_similar_names(make_user: MakeUser) -> None:
    result = make_user().ok("GET", "/api/restaurants?query=Spice House 7")
    assert result["restaurants"] == []
    assert result["similar_restaurants"][0]["id"] == "R007"


def test_empty_search_says_what_the_city_has(make_user: MakeUser) -> None:
    result = make_user(city="Delhi").ok("GET", "/api/restaurants?cuisine=South Indian")
    assert result["restaurants"] == []
    assert result["notices"][0]["message"].endswith(
        "Chinese, Desserts, Healthy, North Indian, Seafood, Street Food."
    )


def test_a_hidden_dish_is_explained_not_denied(make_user: MakeUser) -> None:
    user = make_user(diet="veg", allergens=["peanut"])
    notice = user.ok("GET", "/api/restaurants?query=lemon rice")["notices"][0]["message"]
    assert "Lemon Rice contains peanut" in notice and "No dish is named" not in notice


def test_empty_search_offers_real_safe_dishes(make_user: MakeUser) -> None:
    user = make_user(diet="jain", allergens=["gluten"], city="Chennai")
    notice = user.ok("GET", "/api/restaurants?query=jain")["notices"][0]["message"]
    assert "No dish is named 'jain'" in notice and "Millet Khichdi" in notice
    eggless = make_user(diet="nonveg", allergens=["egg"], city="Delhi")
    notice = eggless.ok("GET", "/api/restaurants?query=egg fried rice")["notices"][0]["message"]
    offers = notice.split("profile: ")[1]
    assert offers.startswith("Schezwan Fried Rice") and "Egg" not in offers
    assert re.search(r'from "[^"]+ \d+" \(₹\d+, arrives in \d+ minutes\)', offers)


def test_dish_words_beat_misleading_restaurant_names(make_user: MakeUser) -> None:
    result = make_user(city="Chennai").ok("GET", "/api/restaurants?query=biryanis&limit=25")
    assert {r["cuisine"] for r in result["restaurants"]} == {"Biryani"}
    by_name = make_user(city="Chennai").ok("GET", "/api/restaurants?query=Biryani Hub 96")
    assert [r["id"] for r in by_name["restaurants"]] == ["R096"]


def test_dish_not_sold_in_city(make_user: MakeUser) -> None:
    result = make_user(city="Delhi").ok("GET", "/api/restaurants?query=chicken biryani")
    assert (result["total"], result["hidden_unsafe_dishes"]) == (0, 0)


def test_closed_restaurants_are_hidden_unless_asked(make_user: MakeUser) -> None:
    user = make_user()
    shown = {r["id"] for r in user.ok("GET", "/api/restaurants?limit=25")["restaurants"]}
    everything = {r["id"] for r in user.ok("GET", "/api/restaurants?limit=25&open_only=false")["restaurants"]}
    assert everything - shown == {"R013", "R091"}


def test_restaurants_serving_now_come_first(make_user: MakeUser, clock: Clock) -> None:
    found = make_user(city="Mumbai").ok("GET", "/api/restaurants?limit=25")["restaurants"]
    evening = [r["open_hours"].startswith("18") for r in found]
    assert any(evening) and evening == sorted(evening)


def test_city_without_restaurants(make_user: MakeUser) -> None:
    result = make_user(city="Vijayawada").ok("GET", "/api/restaurants")
    assert result["restaurants"] == [] and result["notices"][0]["code"] == "CITY_NOT_SERVED"


@pytest.mark.parametrize("query", ["max_prise=100", "min_spice=9", "limit=0", "diet=vegan", "max_price=-1"])
def test_bad_filters_are_refused(make_user: MakeUser, query: str) -> None:
    assert make_user().error("GET", f"/api/restaurants?{query}") == "VALIDATION_ERROR"


def test_menu_filters_and_unknown_restaurant(make_user: MakeUser) -> None:
    user = make_user("jain")
    menu = user.ok("GET", "/api/restaurants/R001/menu?safe_only=true&max_price=300&query=idli")
    assert menu["dishes"] and all(d["price"] <= 300 and "Idli" in d["name"] for d in menu["dishes"])
    assert user.error("GET", "/api/restaurants/R999/menu") == "NOT_FOUND"
