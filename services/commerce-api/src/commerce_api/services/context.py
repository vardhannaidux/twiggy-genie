"""Facts about the current user and moment that catalogue, cart and order code share."""

from dataclasses import dataclass
from datetime import datetime

from twiggy_shared.contracts import Notice

from commerce_api.config import Settings
from commerce_api.db.models import Profile, Restaurant, User
from commerce_api.domain.delivery import CITY_CENTRES, Point, distance_km, eta_minutes, within_hours
from commerce_api.domain.safety import FoodRules
from commerce_api.errors import ApiError


def food_rules(profile: Profile) -> FoodRules:
    return FoodRules(
        diet=profile.diet,
        allergens=frozenset(profile.allergens),
        unverified_allergens=frozenset(profile.unverified_allergens),
    )


@dataclass(frozen=True)
class Context:
    user: User
    # Passed in rather than read from the clock, so tests can control time.
    now: datetime
    settings: Settings

    @property
    def profile(self) -> Profile:
        return self.user.profile

    def distance_to(self, restaurant: Restaurant) -> float | None:
        """None when we do not know where the user is."""
        home = CITY_CENTRES.get(self.profile.city or "")
        return distance_km(home, Point(restaurant.lat, restaurant.lng)) if home else None

    def eta(self, restaurant: Restaurant, prep_minutes: list[int]) -> int | None:
        km = self.distance_to(restaurant)
        return None if km is None or not prep_minutes else eta_minutes(prep_minutes, km)

    def in_hours(self, restaurant: Restaurant) -> bool:
        return within_hours(restaurant.opens_at, restaurant.closes_at, self.now)

    def require_open(self, restaurant: Restaurant) -> None:
        if not restaurant.is_open or (self.settings.enforce_open_hours and not self.in_hours(restaurant)):
            raise ApiError(
                409,
                "RESTAURANT_CLOSED",
                f"{restaurant.name} is closed and cannot take orders.",
                {"restaurant_id": restaurant.id},
            )

    def restaurant_notices(self, restaurant: Restaurant) -> list[Notice]:
        notices = []
        if not restaurant.is_open:
            notices.append(Notice(code="RESTAURANT_CLOSED", message=f"{restaurant.name} is closed."))
        elif not self.in_hours(restaurant):
            hours = f"{restaurant.opens_at:%H:%M}-{restaurant.closes_at:%H:%M}"
            notices.append(
                Notice(code="OUTSIDE_OPEN_HOURS", message=f"{restaurant.name} usually serves {hours} IST.")
            )
        if self.profile.city and restaurant.city != self.profile.city:
            message = f"{restaurant.name} is in {restaurant.city}, not {self.profile.city}."
            notices.append(Notice(code="OUT_OF_DELIVERY_AREA", message=message))
        return notices
