"""Cart and orders."""

from fastapi import APIRouter
from twiggy_shared.contracts import CartOut, OrderOut, PlaceOrderOut, PreviewOut, UsualDish

from commerce_api.api.dependencies import ContextDep, SessionDep
from commerce_api.schemas import CartItemRequest, PlaceOrderRequest
from commerce_api.services import carts, orders, usual

router = APIRouter(prefix="/api", tags=["cart and orders"])


@router.get("/cart")
def view_cart(session: SessionDep, context: ContextDep) -> CartOut:
    return carts.view_cart(session, context)


@router.post("/cart/items")
def change_cart_item(body: CartItemRequest, session: SessionDep, context: ContextDep) -> CartOut:
    """Add a dish, set its quantity, or remove it with mode set and quantity 0."""
    return carts.change_item(session, body, context)


@router.delete("/cart")
def empty_cart(session: SessionDep, context: ContextDep) -> CartOut:
    return carts.empty_cart(session, context)


@router.post("/orders/preview")
def preview_order(session: SessionDep, context: ContextDep) -> PreviewOut:
    """Check the cart and issue the confirmation id that placing an order needs."""
    return orders.preview_order(session, context)


@router.post("/orders")
def place_order(body: PlaceOrderRequest, session: SessionDep, context: ContextDep) -> PlaceOrderOut:
    """Place the previewed order, or ask for a second confirmation if it is costly."""
    return orders.place_order(session, body.confirmation_id, context)


@router.get("/orders")
def list_orders(session: SessionDep, context: ContextDep) -> list[OrderOut]:
    return orders.list_orders(session, context)


@router.get("/me/usual")
def usual_dishes(session: SessionDep, context: ContextDep) -> list[UsualDish]:
    """The user's most ordered dishes that they can still order."""
    return usual.usual_dishes(session, context)


@router.get("/orders/{order_id}")
def track_order(order_id: str, session: SessionDep, context: ContextDep) -> OrderOut:
    return orders.track_order(session, order_id, context)


@router.post("/orders/{order_id}/cancel")
def cancel_order(order_id: str, session: SessionDep, context: ContextDep) -> OrderOut:
    return orders.cancel_order(session, order_id, context)
