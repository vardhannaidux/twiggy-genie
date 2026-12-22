"""Preview, confirm, place, track and cancel."""

import secrets
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session
from twiggy_shared.contracts import (
    Notice,
    OrderEventOut,
    OrderItemOut,
    OrderOut,
    PlaceOrderOut,
    PreviewOut,
)
from twiggy_shared.vocabulary import OrderStatus

from commerce_api.db.models import Cart, Confirmation, Order, OrderEvent, OrderItem
from commerce_api.domain.delivery import travel_minutes
from commerce_api.domain.lifecycle import CANCELLABLE, Schedule, build_schedule, minutes_remaining, reached
from commerce_api.errors import ApiError
from commerce_api.security import hash_token
from commerce_api.services.carts import (
    cart_total,
    describe_cart,
    lock_cart,
    require_safe,
    spending_notices,
)
from commerce_api.services.context import Context, food_rules


def _require_orderable(cart: Cart, context: Context) -> None:
    """All guardrails, run at preview and again when placing, because anything
    may have changed in between."""
    if not cart.items or cart.restaurant is None:
        raise ApiError(409, "CART_EMPTY", "The cart is empty.")
    context.require_open(cart.restaurant)
    rules = food_rules(context.profile)
    for item in cart.items:
        require_safe(item.dish, rules)
    if context.distance_to(cart.restaurant) is None:
        raise ApiError(409, "CITY_UNKNOWN", "Set a city we can locate in the profile before ordering.")


def _address(context: Context) -> str:
    return f"{context.profile.address or 'City centre'}, {context.profile.city}"


def _issue_confirmation(
    session: Session, cart: Cart, stage: int, context: Context
) -> tuple[str, Confirmation]:
    confirmation_id = "cnf_" + secrets.token_urlsafe(32)
    confirmation = Confirmation(
        id_hash=hash_token(confirmation_id),
        user_id=cart.user_id,
        cart_version=cart.version,
        total=cart_total(cart),
        stage=stage,
        expires_at=context.now + timedelta(minutes=context.settings.confirmation_ttl_minutes),
    )
    session.add(confirmation)
    return confirmation_id, confirmation


def preview_order(session: Session, context: Context) -> PreviewOut:
    cart = lock_cart(session, context.user.id)
    session.refresh(context.profile)
    _require_orderable(cart, context)
    confirmation_id, confirmation = _issue_confirmation(session, cart, 1, context)
    session.commit()
    reasons = spending_notices(confirmation.total, context.profile.budget)
    return PreviewOut(
        **describe_cart(cart, context).model_dump(),
        delivery_address=_address(context),
        confirmation_id=confirmation_id,
        expires_at=confirmation.expires_at,
        requires_reconfirmation=bool(reasons),
        reconfirmation_reasons=reasons,
    )


def _check_confirmation(session: Session, confirmation_id: str, cart: Cart, context: Context) -> Confirmation:
    confirmation = session.scalar(
        select(Confirmation).where(
            Confirmation.id_hash == hash_token(confirmation_id),
            # Someone else's id looks the same as one that never existed.
            Confirmation.user_id == context.user.id,
        )
    )
    again = "Call preview_order again and show the user the result."
    if confirmation is None:
        raise ApiError(409, "CONFIRMATION_INVALID", f"This confirmation id is not valid. {again}")
    if confirmation.consumed_at is not None:
        order_id = session.scalar(select(Order.id).where(Order.confirmation_hash == confirmation.id_hash))
        details = {"order_id": order_id} if order_id else {}
        raise ApiError(409, "CONFIRMATION_USED", "This confirmation id was already used.", details)
    if confirmation.expires_at <= context.now:
        raise ApiError(409, "CONFIRMATION_EXPIRED", f"This confirmation id has expired. {again}")
    # The total can also change without the cart changing, if a price is updated.
    if confirmation.cart_version != cart.version or confirmation.total != cart_total(cart):
        raise ApiError(409, "CONFIRMATION_STALE", f"The cart or profile changed after the preview. {again}")
    return confirmation


def place_order(session: Session, confirmation_id: str, context: Context) -> PlaceOrderOut:
    # The lock makes parallel calls take turns, so only the first sees an unused id.
    cart = lock_cart(session, context.user.id)
    session.refresh(context.profile)
    confirmation = _check_confirmation(session, confirmation_id, cart, context)
    _require_orderable(cart, context)
    confirmation.consumed_at = context.now

    reasons = spending_notices(confirmation.total, context.profile.budget)
    if reasons and confirmation.stage == 1:
        new_id, second = _issue_confirmation(session, cart, 2, context)
        session.commit()
        return PlaceOrderOut(
            status="reconfirmation_required",
            confirmation_id=new_id,
            expires_at=second.expires_at,
            total=second.total,
            reasons=[
                *reasons,
                Notice(code="NOT_PLACED", message="Nothing has been ordered yet."),
            ],
        )

    order = _create_order(cart, confirmation, context)
    session.add(order)
    cart.items.clear()
    cart.restaurant = None
    cart.version += 1
    session.commit()
    return PlaceOrderOut(status="placed", order=_describe_order(order, context), total=order.total)


def _create_order(cart: Cart, confirmation: Confirmation, context: Context) -> Order:
    if cart.restaurant is None or (km := context.distance_to(cart.restaurant)) is None:
        raise RuntimeError("_require_orderable must run first")
    return Order(
        id="ord_" + secrets.token_hex(8),
        user_id=cart.user_id,
        restaurant=cart.restaurant,
        confirmation_hash=confirmation.id_hash,
        status=OrderStatus.PLACED,
        total=confirmation.total,
        delivery_address=_address(context),
        prep_minutes=max(item.dish.prep_minutes for item in cart.items),
        travel_minutes=travel_minutes(km),
        simulation_speed=context.settings.simulation_speed,
        placed_at=context.now,
        items=[
            OrderItem(
                dish_id=item.dish_id,
                name=item.dish.name,
                unit_price=item.dish.price,
                quantity=item.quantity,
            )
            for item in cart.items
        ],
        events=[OrderEvent(status=OrderStatus.PLACED, at=context.now)],
    )


def _schedule(order: Order) -> Schedule:
    return build_schedule(order.placed_at, order.prep_minutes, order.travel_minutes, order.simulation_speed)


def _advance(order: Order, now_schedule: Schedule) -> None:
    """Record every stage reached since the last look, each at the time it was due."""
    if order.status == OrderStatus.CANCELLED:
        return
    recorded = {event.status for event in order.events}
    order.events.extend(OrderEvent(status=s, at=at) for s, at in now_schedule if s not in recorded)
    order.status = now_schedule[-1][0]


def _describe_order(order: Order, context: Context) -> OrderOut:
    eta = order.prep_minutes + order.travel_minutes
    remaining = minutes_remaining(_schedule(order), context.now, order.simulation_speed, eta)
    return OrderOut(
        id=order.id,
        status=OrderStatus(order.status),
        restaurant_id=order.restaurant_id,
        restaurant_name=order.restaurant.name,
        items=[OrderItemOut.model_validate(item) for item in order.items],
        total=order.total,
        delivery_address=order.delivery_address,
        eta_minutes=eta,
        minutes_remaining=None if order.status == OrderStatus.CANCELLED else remaining,
        can_cancel=order.status in CANCELLABLE,
        placed_at=order.placed_at,
        events=[OrderEventOut.model_validate(event) for event in order.events],
    )


def _lock_order(session: Session, order_id: str, context: Context) -> Order:
    order = session.scalar(
        select(Order).where(Order.id == order_id, Order.user_id == context.user.id).with_for_update(of=Order)
    )
    if order is None:
        # The same answer for "does not exist" and "belongs to someone else".
        raise ApiError(404, "NOT_FOUND", f"You have no order {order_id}.")
    _advance(order, reached(_schedule(order), context.now))
    return order


def track_order(session: Session, order_id: str, context: Context) -> OrderOut:
    order = _lock_order(session, order_id, context)
    session.commit()
    return _describe_order(order, context)


def watch_order(session: Session, order_id: str, context: Context) -> tuple[OrderOut, datetime | None]:
    """The order and when its status changes next. None once nothing more will happen."""
    order = _lock_order(session, order_id, context)
    session.commit()
    upcoming = [at for _, at in _schedule(order) if at > context.now]
    finished = order.status == OrderStatus.CANCELLED or not upcoming
    return _describe_order(order, context), None if finished else upcoming[0]


def cancel_order(session: Session, order_id: str, context: Context) -> OrderOut:
    order = _lock_order(session, order_id, context)
    if order.status not in CANCELLABLE:
        status = order.status
        session.commit()  # keep the stages just recorded
        raise ApiError(
            409,
            "CANCEL_NOT_ALLOWED",
            f"This order is {status}. Orders can be cancelled only before preparation starts.",
            {"status": status},
        )
    order.status = OrderStatus.CANCELLED
    order.events.append(OrderEvent(status=OrderStatus.CANCELLED, at=context.now))
    session.commit()
    return _describe_order(order, context)


def list_orders(session: Session, context: Context, limit: int = 20) -> list[OrderOut]:
    orders = session.scalars(
        select(Order)
        .where(Order.user_id == context.user.id)
        .order_by(Order.placed_at.desc(), Order.id)
        .limit(limit)
        .with_for_update(of=Order)
    ).all()
    for order in orders:
        _advance(order, reached(_schedule(order), context.now))
    session.commit()
    return [_describe_order(order, context) for order in orders]
