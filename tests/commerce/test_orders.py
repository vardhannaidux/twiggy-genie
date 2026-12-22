import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import pytest
from commerce_api.db.models import Cart, Dish, Restaurant
from sqlalchemy import Engine, select, text, update

from tests.commerce.conftest import ApiUser, Clock

MakeUser = Callable[..., ApiUser]
pytestmark = pytest.mark.usefixtures("clock")

DOSA = "D0001"  # R001, Bengaluru, ₹343, veg
UPMA = "D0003"  # R001, ₹343, contains gluten and tree nut


# Cart


def test_add_set_and_remove(make_user: MakeUser) -> None:
    user = make_user()
    assert user.add(DOSA)["total"] == 343
    assert user.add(DOSA)["items"][0]["quantity"] == 2
    assert user.add(DOSA, 3, mode="set")["items"][0]["quantity"] == 3
    empty = user.add(DOSA, 0, mode="set")
    assert (empty["items"], empty["restaurant"], empty["total"]) == ([], None, 0)
    assert user.ok("GET", "/api/cart") == empty


def test_cart_eta_uses_the_slowest_dish(make_user: MakeUser) -> None:
    user = make_user()
    fast = user.add(DOSA)["eta_minutes"]  # 10 minutes to prepare
    assert user.add("D0005")["eta_minutes"] == fast + 20  # 30 minutes
    assert user.add("D0002")["eta_minutes"] == fast + 20  # 18 minutes, no change


@pytest.mark.parametrize(
    "body",
    [
        {"quantity": 0},
        {"quantity": -1},
        {"quantity": 51},
        {"quantity": "many"},
        {"mode": "remove"},
        {"quantity": 1.5},
    ],
)
def test_bad_quantities(make_user: MakeUser, body: dict[str, object]) -> None:
    assert make_user().error("POST", "/api/cart/items", json={"dish_id": DOSA} | body) == "VALIDATION_ERROR"


def test_quantity_limit_and_unknown_dish(make_user: MakeUser) -> None:
    user = make_user()
    user.add(DOSA, 50)
    assert user.add_error(DOSA) == "QUANTITY_LIMIT"
    assert user.add_error("D9999") == "NOT_FOUND"


def test_one_restaurant_per_cart(make_user: MakeUser) -> None:
    user = make_user()
    user.add(DOSA)
    assert user.add_error("D0151") == "CART_RESTAURANT_CONFLICT"
    assert user.ok("GET", "/api/cart")["items"][0]["dish_id"] == DOSA
    replaced = user.add("D0151", replace_cart=True)
    assert [i["dish_id"] for i in replaced["items"]] == ["D0151"]


def test_carts_are_private(make_user: MakeUser) -> None:
    first, second = make_user(), make_user()
    first.add(DOSA)
    assert second.ok("GET", "/api/cart")["items"] == []


# Confirmation


def test_full_order(make_user: MakeUser) -> None:
    user = make_user(budget=1000)
    user.add(DOSA, 2)
    preview = user.preview()
    assert preview["total"] == 686 and not preview["requires_reconfirmation"]
    placed = user.place(preview["confirmation_id"])
    assert placed["status"] == "placed"
    order = placed["order"]
    assert (order["status"], order["total"], order["can_cancel"]) == ("PLACED", 686, True)
    assert order["eta_minutes"] == order["minutes_remaining"] == preview["eta_minutes"]
    assert user.ok("GET", "/api/cart")["items"] == []
    assert [o["id"] for o in user.ok("GET", "/api/orders")] == [order["id"]]


def test_order_needs_a_real_confirmation(make_user: MakeUser) -> None:
    user = make_user()
    user.add(DOSA)
    for made_up in ("", "cnf_guess", "yes", "x" * 200):
        assert user.place_error(made_up) == "CONFIRMATION_INVALID"
    assert user.error("POST", "/api/orders", json={}) == "VALIDATION_ERROR"
    assert user.ok("GET", "/api/orders") == []


def test_confirmation_is_single_use(make_user: MakeUser) -> None:
    user = make_user()
    user.add(DOSA)
    used = user.preview()["confirmation_id"]
    user.place(used)
    user.add(DOSA)
    assert user.place_error(used) == "CONFIRMATION_USED"


def test_confirmation_expires(make_user: MakeUser, clock: Clock) -> None:
    user = make_user()
    user.add(DOSA)
    preview = user.preview()
    clock.advance(minutes=5)
    assert user.place_error(preview["confirmation_id"]) == "CONFIRMATION_EXPIRED"
    fresh = user.preview()
    clock.advance(minutes=4, seconds=59)
    assert user.place(fresh["confirmation_id"])["status"] == "placed"


def test_confirmation_belongs_to_one_user(make_user: MakeUser) -> None:
    owner, thief = make_user(), make_user()
    for user in (owner, thief):
        user.add(DOSA)
    stolen = owner.preview()["confirmation_id"]
    assert thief.place_error(stolen) == "CONFIRMATION_INVALID"
    assert owner.place(stolen)["status"] == "placed"


def test_any_change_voids_the_confirmation(make_user: MakeUser) -> None:
    user = make_user()
    changes: list[Callable[[], object]] = [
        lambda: user.add(DOSA),
        lambda: user.add(DOSA, 5, mode="set"),
        lambda: user.ok("PATCH", "/api/me/profile", json={"allergens": ["soy"]}),
        lambda: (user.ok("DELETE", "/api/cart"), user.add(DOSA)),
    ]
    user.add(DOSA)
    for change in changes:
        confirmation_id = user.preview()["confirmation_id"]
        change()
        assert user.place_error(confirmation_id) == "CONFIRMATION_STALE"


def test_empty_cart_cannot_be_previewed(make_user: MakeUser) -> None:
    assert make_user().error("POST", "/api/orders/preview") == "CART_EMPTY"


def test_price_change_voids_the_confirmation(make_user: MakeUser, engine: Engine) -> None:
    user = make_user()
    user.add("D0002")
    confirmation_id = user.preview()["confirmation_id"]
    with engine.begin() as connection:
        connection.execute(update(Dish).where(Dish.id == "D0002").values(price=Dish.price + 1))
    try:
        assert user.place_error(confirmation_id) == "CONFIRMATION_STALE"
    finally:
        with engine.begin() as connection:
            connection.execute(update(Dish).where(Dish.id == "D0002").values(price=Dish.price - 1))


def test_restaurant_closing_after_preview(make_user: MakeUser, engine: Engine) -> None:
    user = make_user()
    user.add(DOSA)
    confirmation_id = user.preview()["confirmation_id"]
    with engine.begin() as connection:
        connection.execute(update(Restaurant).where(Restaurant.id == "R001").values(is_open=False))
    try:
        assert user.place_error(confirmation_id) == "RESTAURANT_CLOSED"
        assert user.error("POST", "/api/orders/preview") == "RESTAURANT_CLOSED"
    finally:
        with engine.begin() as connection:
            connection.execute(update(Restaurant).where(Restaurant.id == "R001").values(is_open=True))


def test_new_allergy_blocks_a_dish_already_in_the_cart(make_user: MakeUser) -> None:
    user = make_user()
    user.add(UPMA)
    user.ok("PATCH", "/api/me/profile", json={"allergens": ["gluten"]})
    assert user.ok("GET", "/api/cart")["items"][0]["unsafe_reasons"] == ["contains gluten"]
    assert user.error("POST", "/api/orders/preview") == "ALLERGEN_CONFLICT"
    assert user.add(UPMA, 0, mode="set")["items"] == []


def wait_until_blocked(engine: Engine, count: int) -> None:
    """Wait until this many of our database sessions are stuck behind a lock."""
    query = text(
        "SELECT count(*) FROM pg_stat_activity "
        "WHERE datname = current_database() AND wait_event_type = 'Lock'"
    )
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        with engine.connect() as connection:
            if connection.scalar(query) == count:
                return
        time.sleep(0.05)
    pytest.fail(f"{count} requests never ran at the same time")


def test_parallel_placing_creates_one_order(make_user: MakeUser, engine: Engine) -> None:
    """Holds the cart row until all 8 requests are waiting, so they truly collide.

    Simply starting 8 threads is not enough: the first can finish before the
    second begins, and the test then passes even without the lock.
    """
    user = make_user()
    user.add(DOSA)
    body = {"confirmation_id": user.preview()["confirmation_id"]}
    user_id = user.ok("GET", "/api/me")["id"]
    with ThreadPoolExecutor(8) as pool:
        with engine.begin() as connection:
            connection.execute(select(Cart.user_id).where(Cart.user_id == user_id).with_for_update())
            pending = [pool.submit(user.call, "POST", "/api/orders", json=body) for _ in range(8)]
            wait_until_blocked(engine, 8)
        responses = [p.result() for p in pending]
    assert sorted(r.status_code for r in responses) == [200] + [409] * 7
    refused = {r.json()["error"]["code"] for r in responses if r.status_code == 409}
    assert refused == {"CONFIRMATION_USED"}
    assert len(user.ok("GET", "/api/orders")) == 1


# Budget


def exact_total(engine: Engine, total: int) -> None:
    with engine.begin() as connection:
        connection.execute(update(Dish).where(Dish.id == "D0002").values(price=total))


@pytest.mark.parametrize(("total", "asks_again"), [(2000, False), (2001, True)])
def test_second_confirmation_above_2000(
    make_user: MakeUser, engine: Engine, total: int, asks_again: bool
) -> None:
    with engine.connect() as connection:
        original = connection.scalar(select(Dish.price).where(Dish.id == "D0002"))
    exact_total(engine, total)
    try:
        user = make_user()
        user.add("D0002")
        preview = user.preview()
        assert preview["requires_reconfirmation"] == asks_again
        first = user.place(preview["confirmation_id"])
        if not asks_again:
            assert first["status"] == "placed"
            return
        assert first["status"] == "reconfirmation_required" and first["order"] is None
        assert first["reasons"][0]["code"] == "HIGH_VALUE"
        assert user.ok("GET", "/api/orders") == []
        # The first id is spent. Only the new one works.
        assert user.place_error(preview["confirmation_id"]) == "CONFIRMATION_USED"
        assert user.place(first["confirmation_id"])["status"] == "placed"
    finally:
        assert original is not None
        exact_total(engine, original)


def test_over_budget_needs_a_second_confirmation(make_user: MakeUser) -> None:
    user = make_user(budget=342)
    assert user.add(DOSA)["notices"][0]["code"] == "OVER_BUDGET"
    first = user.place(user.preview()["confirmation_id"])
    assert first["status"] == "reconfirmation_required"
    # Changing the cart after the first yes needs a new preview.
    user.add(DOSA)
    assert user.place_error(first["confirmation_id"]) == "CONFIRMATION_STALE"


# Tracking


def place_one(user: ApiUser) -> str:
    user.add(DOSA)
    return user.place(user.preview()["confirmation_id"])["order"]["id"]


def test_order_moves_through_every_stage(make_user: MakeUser, clock: Clock) -> None:
    user = make_user()
    order_id = place_one(user)
    seen = []
    for seconds in (0, 15, 45, 60, 600):  # simulation runs 10x: 10 minutes of cooking take 1
        clock.advance(seconds=seconds)
        seen.append(user.ok("GET", f"/api/orders/{order_id}"))
    stages = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
    assert [o["status"] for o in seen] == stages
    assert [e["status"] for e in seen[-1]["events"]] == stages
    remaining = [o["minutes_remaining"] for o in seen]
    assert remaining == sorted(remaining, reverse=True) and remaining[-1] == 0


def test_stages_missed_between_looks_are_still_recorded(make_user: MakeUser, clock: Clock) -> None:
    user = make_user()
    order_id = place_one(user)
    clock.advance(hours=1)
    events = user.ok("GET", f"/api/orders/{order_id}")["events"]
    assert len(events) == 5
    assert [e["at"] for e in events] == sorted(e["at"] for e in events)


def test_cancel_before_preparation(make_user: MakeUser, clock: Clock) -> None:
    user = make_user()
    order_id = place_one(user)
    clock.advance(seconds=59)
    cancelled = user.ok("POST", f"/api/orders/{order_id}/cancel")
    assert (cancelled["status"], cancelled["can_cancel"]) == ("CANCELLED", False)
    clock.advance(hours=1)
    assert user.ok("GET", f"/api/orders/{order_id}")["status"] == "CANCELLED"
    assert user.error("POST", f"/api/orders/{order_id}/cancel") == "CANCEL_NOT_ALLOWED"


def test_cancel_after_preparation_starts(make_user: MakeUser, clock: Clock) -> None:
    user = make_user()
    order_id = place_one(user)
    clock.advance(seconds=60)
    assert user.error("POST", f"/api/orders/{order_id}/cancel") == "CANCEL_NOT_ALLOWED"
    assert user.ok("GET", f"/api/orders/{order_id}")["status"] == "PREPARING"


def test_orders_are_private(make_user: MakeUser) -> None:
    owner, other = make_user(), make_user()
    order_id = place_one(owner)
    assert other.error("GET", f"/api/orders/{order_id}") == "NOT_FOUND"
    assert other.error("POST", f"/api/orders/{order_id}/cancel") == "NOT_FOUND"
    assert other.ok("GET", "/api/orders") == []


# Agreed defaults (ROADMAP section 3)


def test_brief_example_user_can_order_r001_with_a_warning(make_user: MakeUser) -> None:
    user = make_user("veg", city="Vijayawada", allergens=["peanuts"], budget=500)
    assert "OUT_OF_DELIVERY_AREA" in {n["code"] for n in user.add(DOSA)["notices"]}
    assert user.place(user.preview()["confirmation_id"])["status"] == "placed"


def test_outside_hours_warns_but_does_not_block(make_user: MakeUser, clock: Clock) -> None:
    clock.advance(hours=14)  # 03:00 IST
    assert "OUTSIDE_OPEN_HOURS" in {n["code"] for n in make_user().add(DOSA)["notices"]}


def test_unlocatable_city_cannot_order(make_user: MakeUser) -> None:
    user = make_user(city="Atlantis")
    assert user.add(DOSA)["eta_minutes"] is None
    assert user.error("POST", "/api/orders/preview") == "CITY_UNKNOWN"
