"""All tables. Importing this package registers them on Base.metadata."""

from commerce_api.db.models.accounts import AuthToken, Profile, User
from commerce_api.db.models.catalogue import Dish, Restaurant
from commerce_api.db.models.orders import Cart, CartItem, Confirmation, Order, OrderEvent, OrderItem

__all__ = [
    "AuthToken",
    "Cart",
    "CartItem",
    "Confirmation",
    "Dish",
    "Order",
    "OrderEvent",
    "OrderItem",
    "Profile",
    "Restaurant",
    "User",
]
