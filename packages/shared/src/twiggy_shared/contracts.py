"""Catalogue, cart and order responses.

The Commerce API returns these and the MCP server publishes them as tool output
schemas, so the two cannot drift apart. Money is whole rupees.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from twiggy_shared.vocabulary import Allergen, OrderStatus, VegType


class _Contract(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Notice(_Contract):
    """Something the user should know. It does not block the request."""

    code: str
    message: str


class DishOut(_Contract):
    id: str
    name: str
    veg_type: VegType
    jain_friendly: bool
    spice_level: int = Field(description="0 (mild) to 5 (very hot)")
    allergens: list[Allergen] = Field(description="Listed allergens. Cross-contamination is not recorded")
    price: int
    prep_minutes: int
    rating: float
    eta_minutes: int | None = Field(description="Preparation plus travel to the user's city")


class MenuDishOut(DishOut):
    restaurant_id: str
    safe_for_you: bool
    unsafe_reasons: list[str]


class RestaurantOut(_Contract):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    price_band: int
    is_open: bool
    open_hours: str
    distance_km: float | None


class RestaurantMatch(RestaurantOut):
    min_eta_minutes: int | None
    matching_dishes: list[DishOut] = Field(description="Up to 3 dishes that fit the search and the profile")
    matching_dish_count: int


class SimilarRestaurant(_Contract):
    id: str
    name: str
    city: str
    cuisine: str


class SearchResult(_Contract):
    restaurants: list[RestaurantMatch]
    total: int = Field(description="Matching restaurants before the limit")
    hidden_unsafe_dishes: int = Field(description="Dishes that fit the search but not the user's profile")
    hidden_reasons: list[str]
    similar_restaurants: list[SimilarRestaurant] = Field(
        description="Close names when nothing matched. Ask the user before using one"
    )
    notices: list[Notice]


class MenuOut(_Contract):
    restaurant: RestaurantOut
    dishes: list[MenuDishOut]
    notices: list[Notice]


class CartItemOut(_Contract):
    dish_id: str
    name: str
    unit_price: int
    quantity: int
    line_total: int
    unsafe_reasons: list[str] = Field(description="Set if the profile changed after this was added")


class CartOut(_Contract):
    restaurant: RestaurantOut | None
    items: list[CartItemOut]
    total: int
    eta_minutes: int | None
    version: int
    notices: list[Notice]


class PreviewOut(CartOut):
    delivery_address: str
    confirmation_id: str = Field(description="Needed by place_order. Single use, tied to this exact cart")
    expires_at: datetime
    requires_reconfirmation: bool = Field(description="True if place_order will ask the user a second time")
    reconfirmation_reasons: list[Notice]


class OrderItemOut(_Contract):
    dish_id: str
    name: str
    unit_price: int
    quantity: int


class OrderEventOut(_Contract):
    status: OrderStatus
    at: datetime


class OrderOut(_Contract):
    id: str
    status: OrderStatus
    restaurant_id: str
    restaurant_name: str
    items: list[OrderItemOut]
    total: int
    delivery_address: str
    eta_minutes: int = Field(description="Estimate made when the order was placed")
    minutes_remaining: int | None
    can_cancel: bool
    placed_at: datetime
    events: list[OrderEventOut]


class UsualDish(_Contract):
    """Something the user has ordered before and can order again."""

    dish: DishOut
    restaurant_id: str
    restaurant_name: str
    times_ordered: int


class PlaceOrderOut(_Contract):
    """Either a placed order, or a request to ask the user once more."""

    status: Literal["placed", "reconfirmation_required"]
    order: OrderOut | None = None
    confirmation_id: str | None = Field(None, description="New id to use after the user confirms again")
    expires_at: datetime | None = None
    total: int
    reasons: list[Notice] = []
