"""The cart. Every change takes the user's cart lock and raises its version."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from twiggy_shared.contracts import CartItemOut, CartOut, Notice, RestaurantOut

from commerce_api.db.models import Cart, CartItem, Dish
from commerce_api.db.models.orders import MAX_QUANTITY
from commerce_api.domain.safety import FoodRules, find_conflicts
from commerce_api.errors import ApiError
from commerce_api.schemas import CartItemRequest
from commerce_api.services.catalogue import describe_restaurant
from commerce_api.services.context import Context, food_rules

HIGH_VALUE = 2000


def lock_cart(session: Session, user_id: UUID) -> Cart:
    """Get the cart, creating it if needed, and hold it until the transaction ends.

    Two requests from one user therefore run one after the other, never mixed.
    """
    session.execute(insert(Cart).values(user_id=user_id).on_conflict_do_nothing())
    return session.scalars(
        select(Cart)
        .where(Cart.user_id == user_id)
        .with_for_update(of=Cart)
        .execution_options(populate_existing=True)
    ).one()


def cart_total(cart: Cart) -> int:
    return sum(item.quantity * item.dish.price for item in cart.items)


def spending_notices(total: int, budget: int | None) -> list[Notice]:
    """Reasons to ask the user a second time before ordering."""
    notices = []
    if budget is not None and total > budget:
        message = f"The total of ₹{total} is over the budget of ₹{budget}."
        notices.append(Notice(code="OVER_BUDGET", message=message))
    if total > HIGH_VALUE:
        message = f"The total of ₹{total} is above ₹{HIGH_VALUE}."
        notices.append(Notice(code="HIGH_VALUE", message=message))
    return notices


def require_safe(dish: Dish, rules: FoodRules) -> None:
    if conflicts := find_conflicts(dish, rules):
        first = conflicts[0]
        raise ApiError(
            409,
            first.code,
            f"{dish.name} ({dish.id}) {' and '.join(c.message for c in conflicts)}.",
            {"dish_id": dish.id, "allergens": sorted({a for c in conflicts for a in c.allergens})},
        )


def describe_cart(cart: Cart | None, context: Context) -> CartOut:
    if cart is None or cart.restaurant is None:
        version = cart.version if cart else 1
        return CartOut(restaurant=None, items=[], total=0, eta_minutes=None, version=version, notices=[])
    rules = food_rules(context.profile)
    total = cart_total(cart)
    return CartOut(
        restaurant=RestaurantOut(**describe_restaurant(cart.restaurant, context)),
        items=[
            CartItemOut(
                dish_id=item.dish_id,
                name=item.dish.name,
                unit_price=item.dish.price,
                quantity=item.quantity,
                line_total=item.quantity * item.dish.price,
                unsafe_reasons=[c.message for c in find_conflicts(item.dish, rules)],
            )
            for item in cart.items
        ],
        total=total,
        eta_minutes=context.eta(cart.restaurant, [item.dish.prep_minutes for item in cart.items]),
        version=cart.version,
        notices=context.restaurant_notices(cart.restaurant) + spending_notices(total, context.profile.budget),
    )


def view_cart(session: Session, context: Context) -> CartOut:
    return describe_cart(session.get(Cart, context.user.id), context)


def _new_quantity(request: CartItemRequest, existing: CartItem | None) -> int:
    current = existing.quantity if existing and request.mode == "add" else 0
    quantity = current + request.quantity
    if quantity > MAX_QUANTITY:
        raise ApiError(
            422, "QUANTITY_LIMIT", f"At most {MAX_QUANTITY} of one dish.", {"requested_total": quantity}
        )
    return quantity


def change_item(session: Session, request: CartItemRequest, context: Context) -> CartOut:
    dish = session.get(Dish, request.dish_id)
    if dish is None:
        raise ApiError(404, "NOT_FOUND", f"There is no dish {request.dish_id}.")
    cart = lock_cart(session, context.user.id)
    # Read again now that we hold the lock, in case the profile just changed.
    session.refresh(context.profile)
    existing = next((item for item in cart.items if item.dish_id == dish.id), None)
    quantity = _new_quantity(request, existing)

    if quantity == 0:
        if existing:
            cart.items.remove(existing)
    else:
        require_safe(dish, food_rules(context.profile))
        context.require_open(dish.restaurant)
        if cart.items and cart.restaurant_id != dish.restaurant_id:
            if not request.replace_cart:
                raise ApiError(
                    409,
                    "CART_RESTAURANT_CONFLICT",
                    f"The cart has dishes from {cart.restaurant.name if cart.restaurant else 'elsewhere'}. "
                    "An order comes from one restaurant. Ask the user before replacing the cart.",
                    {"cart_restaurant_id": cart.restaurant_id, "dish_restaurant_id": dish.restaurant_id},
                )
            cart.items.clear()
        if existing:
            existing.quantity = quantity
        else:
            cart.items.append(CartItem(dish_id=dish.id, dish=dish, quantity=quantity, added_at=context.now))
        cart.restaurant = dish.restaurant
    return _save(session, cart, context)


def empty_cart(session: Session, context: Context) -> CartOut:
    cart = lock_cart(session, context.user.id)
    cart.items.clear()
    return _save(session, cart, context)


def _save(session: Session, cart: Cart, context: Context) -> CartOut:
    if not cart.items:
        cart.restaurant = None
    cart.version += 1
    session.commit()
    return describe_cart(cart, context)
