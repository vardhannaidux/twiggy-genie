"""What a user orders most, so Genie can offer "your usual"."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload
from twiggy_shared.contracts import DishOut, UsualDish
from twiggy_shared.vocabulary import OrderStatus

from commerce_api.db.models import Dish, Order, OrderItem
from commerce_api.domain.safety import find_conflicts
from commerce_api.services.catalogue import describe_dish
from commerce_api.services.context import Context, food_rules

USUAL_DISHES = 3


def usual_dishes(session: Session, context: Context) -> list[UsualDish]:
    """Most ordered first. Leaves out dishes the user could not order right now,
    for example after adding an allergy."""
    times = func.count().label("times")
    counted = (
        select(OrderItem.dish_id, times, func.max(Order.placed_at).label("last"))
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.user_id == context.user.id, Order.status != OrderStatus.CANCELLED)
        .group_by(OrderItem.dish_id)
        .subquery()
    )
    rows = session.execute(
        select(Dish, counted.c.times)
        .join(counted, counted.c.dish_id == Dish.id)
        .options(joinedload(Dish.restaurant))
        .order_by(counted.c.times.desc(), counted.c.last.desc(), Dish.id)
    )
    rules = food_rules(context.profile)
    usual = [
        UsualDish(
            dish=DishOut(**describe_dish(dish, dish.restaurant, context)),
            restaurant_id=dish.restaurant_id,
            restaurant_name=dish.restaurant.name,
            times_ordered=count,
        )
        for dish, count in rows
        if dish.restaurant.is_open
        and dish.restaurant.city == context.profile.city
        and not find_conflicts(dish, rules)
    ]
    return usual[:USUAL_DISHES]
