"""Delivery address and "your usual"."""

from collections.abc import Callable

from tests.commerce.conftest import ApiUser

MakeUser = Callable[..., ApiUser]
VEG, NONVEG, PEANUT = "D0001", "D0002", "D0010"


def test_orders_go_to_the_profile_address(make_user: MakeUser) -> None:
    user = make_user(address=" 12, MG Road \n Indiranagar ")
    user.add(VEG)
    assert user.preview()["delivery_address"] == "12, MG Road Indiranagar, Bengaluru"
    user.ok("PATCH", "/api/me/profile", json={"address": None})
    assert user.preview()["delivery_address"] == "City centre, Bengaluru"


def test_changing_the_address_voids_an_open_preview(make_user: MakeUser) -> None:
    user = make_user()
    user.add(VEG)
    preview = user.preview()
    user.ok("PATCH", "/api/me/profile", json={"address": "221B Baker Street"})
    assert user.place_error(preview["confirmation_id"]) == "CONFIRMATION_STALE"


def test_usual_counts_orders_and_follows_the_profile(make_user: MakeUser) -> None:
    user, other = make_user(), make_user()
    assert user.ok("GET", "/api/me/usual") == []

    def order(dish: str) -> str:
        user.add(dish)
        placed = user.place(user.preview()["confirmation_id"])
        order_id: str = placed["order"]["id"]
        return order_id

    order(NONVEG)
    order(PEANUT)
    order(PEANUT)
    user.ok("POST", f"/api/orders/{order(VEG)}/cancel")

    def usual() -> list[tuple[str, int]]:
        return [(u["dish"]["id"], u["times_ordered"]) for u in user.ok("GET", "/api/me/usual")]

    assert usual() == [(PEANUT, 2), (NONVEG, 1)], "cancelled orders do not count"
    user.ok("PATCH", "/api/me/profile", json={"allergens": ["peanut"]})
    assert usual() == [(NONVEG, 1)], "never suggest what has become unsafe"
    assert other.ok("GET", "/api/me/usual") == []
