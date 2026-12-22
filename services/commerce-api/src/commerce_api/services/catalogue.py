"""Restaurant search and menus. Raw descriptions never leave through here."""

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, contains_eager
from twiggy_shared.contracts import (
    DishOut,
    MenuDishOut,
    MenuOut,
    Notice,
    RestaurantMatch,
    RestaurantOut,
    SearchResult,
    SimilarRestaurant,
)
from twiggy_shared.normalise import normalise_allergens

from commerce_api.db.models import Dish, Restaurant
from commerce_api.domain.safety import FoodRules, find_conflicts
from commerce_api.domain.search import matches, most_similar, shared_words
from commerce_api.errors import ApiError
from commerce_api.schemas import MenuFilters, SearchFilters
from commerce_api.services.context import Context, food_rules

DISHES_PER_RESTAURANT = 3
SUGGESTED_DISHES = 5


def describe_restaurant(restaurant: Restaurant, context: Context) -> dict[str, Any]:
    km = context.distance_to(restaurant)
    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "city": restaurant.city,
        "cuisine": restaurant.cuisine,
        "rating": restaurant.rating,
        "price_band": restaurant.price_band,
        "is_open": restaurant.is_open,
        "open_hours": f"{restaurant.opens_at:%H:%M}-{restaurant.closes_at:%H:%M}",
        "distance_km": None if km is None else round(km, 1),
    }


def describe_dish(dish: Dish, restaurant: Restaurant, context: Context) -> dict[str, Any]:
    fields = ("id", "name", "veg_type", "jain_friendly", "spice_level", "allergens", "price")
    return {name: getattr(dish, name) for name in (*fields, "prep_minutes", "rating")} | {
        "eta_minutes": context.eta(restaurant, [dish.prep_minutes])
    }


def _fits_numbers(dish: Dish, filters: MenuFilters) -> bool:
    return (
        (filters.max_price is None or dish.price <= filters.max_price)
        and (filters.min_spice is None or dish.spice_level >= filters.min_spice)
        and (filters.max_spice is None or dish.spice_level <= filters.max_spice)
    )


def _all_rules(filters: SearchFilters, context: Context) -> list[FoodRules]:
    """The profile, plus any extra limits in the request. A dish must pass both,
    so a request can tighten the profile but never loosen it."""
    rules = [food_rules(context.profile)]
    if filters.diet or filters.exclude_allergens:
        extra = normalise_allergens(filters.exclude_allergens)
        diet = filters.diet or context.profile.diet
        rules.append(FoodRules(diet, frozenset(extra.known), frozenset(extra.unverified)))
    return rules


def _match_query(dishes: list[Dish], query: str | None) -> list[Dish]:
    if not query:
        return dishes
    # Dish and cuisine first. Restaurant names mislead: "Biryani Hub 96" sells seafood.
    found = [d for d in dishes if matches(query, d.name, d.restaurant.cuisine)]
    return found or [d for d in dishes if matches(query, d.restaurant.name)]


@dataclass
class _Sorted:
    safe: dict[str, list[Dish]]
    hidden: int
    reasons: list[str]


def _reasons(dish: Dish, rules: list[FoodRules]) -> list[str]:
    return sorted({c.message for rule in rules for c in find_conflicts(dish, rule)})


def _separate_unsafe(dishes: list[Dish], rules: list[FoodRules]) -> _Sorted:
    safe: dict[str, list[Dish]] = defaultdict(list)
    hidden, reasons = 0, set()
    for dish in dishes:
        if conflicts := _reasons(dish, rules):
            hidden += 1
            reasons.update(conflicts)
        else:
            safe[dish.restaurant_id].append(dish)
    return _Sorted(safe, hidden, sorted(reasons))


def _fitting(dishes: list[Dish], filters: SearchFilters, context: Context) -> list[Dish]:
    """Dishes that pass every filter except the words and the food rules."""
    fitting = [d for d in dishes if _fits_numbers(d, filters)]
    if filters.min_rating is not None:
        fitting = [d for d in fitting if d.restaurant.rating >= filters.min_rating]
    if filters.max_eta_minutes is not None:
        etas = {d.id: context.eta(d.restaurant, [d.prep_minutes]) for d in fitting}
        fitting = [d for d in fitting if (eta := etas[d.id]) is not None and eta <= filters.max_eta_minutes]
    return fitting


def _nothing_found(
    in_city: list[Dish], unsafe: list[Dish], cuisines: list[str], filters: SearchFilters, context: Context
) -> Notice:
    """Names real dishes to offer instead. An AI left with nothing tends to invent one."""
    message = f"Nothing matched. Cuisines in {filters.city or context.profile.city}: {', '.join(cuisines)}."
    if unsafe:
        # Without this an AI says the dish does not exist, which is not true.
        why = {d.name.split(" (")[0]: " and ".join(_reasons(d, _all_rules(filters, context))) for d in unsafe}
        named = "; ".join(f"{name} {reason}" for name, reason in list(why.items())[:SUGGESTED_DISHES])
        message = f"Left out because the user cannot have them: {named}. Tell the user this reason. {message}"
    elif filters.query:
        message += f" No dish is named '{filters.query}'."
    if filters.query:
        safe = _separate_unsafe(_fitting(in_city, filters, context), _all_rules(filters, context)).safe
        dishes = [dish for group in safe.values() for dish in group]
        query = filters.query
        dishes.sort(key=lambda d: (-shared_words(query, d.name), -d.rating, d.price, d.id))
        # Sizes such as "(Large)" are the same dish.
        by_name = {d.name.split(" (")[0]: d for d in reversed(dishes)}
        offers = sorted(by_name.values(), key=dishes.index)[:SUGGESTED_DISHES]
        if offers:
            # Restaurant names end in a number, which an AI mistook for minutes when no time was given.
            names = "; ".join(
                f'{d.name} from "{d.restaurant.name}" (₹{d.price}, '
                f"arrives in {context.eta(d.restaurant, [d.prep_minutes])} minutes)"
                for d in offers
            )
            message += f" These fit the other filters and the profile: {names}."
    return Notice(code="NO_MATCH", message=message)


def search_restaurants(session: Session, filters: SearchFilters, context: Context) -> SearchResult:
    city = filters.city or context.profile.city
    served = sorted(session.scalars(select(Restaurant.city).distinct()))
    if city not in served:
        place = f"We do not deliver in {city} yet." if city else "No city is set."
        notice = Notice(code="CITY_NOT_SERVED", message=f"{place} Cities served: {', '.join(served)}.")
        return SearchResult(
            restaurants=[],
            total=0,
            hidden_unsafe_dishes=0,
            hidden_reasons=[],
            similar_restaurants=[],
            notices=[notice],
        )

    # A city has 500 dishes, so filtering here is quick and keeps one copy of the safety rule.
    statement = (
        select(Dish)
        .join(Dish.restaurant)
        .where(Restaurant.city == city)
        .options(contains_eager(Dish.restaurant))
        .order_by(Dish.id)
    )
    if filters.open_only:
        statement = statement.where(Restaurant.is_open)
    in_city = list(session.scalars(statement))
    cuisines = sorted({d.restaurant.cuisine for d in in_city})
    if filters.cuisine:
        in_city = [d for d in in_city if matches(filters.cuisine, d.restaurant.cuisine)]

    named = _match_query(in_city, filters.query)
    fitting = _fitting(named, filters, context)
    result = _separate_unsafe(fitting, _all_rules(filters, context))

    found = []
    for dishes in result.safe.values():
        restaurant = dishes[0].restaurant
        dishes.sort(key=lambda d: (-d.rating, d.price, d.id))
        match = RestaurantMatch(
            **describe_restaurant(restaurant, context),
            min_eta_minutes=context.eta(restaurant, [min(d.prep_minutes for d in dishes)]),
            matching_dishes=[
                DishOut(**describe_dish(d, restaurant, context)) for d in dishes[:DISHES_PER_RESTAURANT]
            ],
            matching_dish_count=len(dishes),
        )
        found.append((not context.in_hours(restaurant), -restaurant.rating, restaurant.id, match))
    found.sort(key=lambda entry: entry[:3])

    return SearchResult(
        restaurants=[entry[3] for entry in found[: filters.limit]],
        total=len(found),
        hidden_unsafe_dishes=result.hidden,
        hidden_reasons=result.reasons,
        similar_restaurants=_similar(in_city, filters.query) if filters.query and not named else [],
        notices=[] if found else [_nothing_found(in_city, fitting, cuisines, filters, context)],
    )


def _similar(dishes: list[Dish], query: str) -> list[SimilarRestaurant]:
    restaurants = {d.restaurant_id: d.restaurant for d in dishes}
    ids = most_similar(query, ((r.id, r.name) for r in restaurants.values()))
    return [SimilarRestaurant.model_validate(restaurants[id_]) for id_ in ids]


def get_menu(session: Session, restaurant_id: str, filters: MenuFilters, context: Context) -> MenuOut:
    restaurant = session.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise ApiError(404, "NOT_FOUND", f"There is no restaurant {restaurant_id}.")
    rules = food_rules(context.profile)
    dishes = []
    for dish in session.scalars(select(Dish).where(Dish.restaurant_id == restaurant_id).order_by(Dish.id)):
        conflicts = find_conflicts(dish, rules)
        if (
            _fits_numbers(dish, filters)
            and (not filters.query or matches(filters.query, dish.name))
            and not (filters.safe_only and conflicts)
        ):
            dishes.append(
                MenuDishOut(
                    **describe_dish(dish, restaurant, context),
                    restaurant_id=restaurant.id,
                    safe_for_you=not conflicts,
                    unsafe_reasons=[c.message for c in conflicts],
                )
            )
    return MenuOut(
        restaurant=RestaurantOut(**describe_restaurant(restaurant, context)),
        dishes=dishes,
        notices=context.restaurant_notices(restaurant),
    )
