"""Checks every tool call the AI asks for, before it reaches the MCP server.

The Commerce API protects the saved profile. This gate adds what only the chat
knows: limits stated in conversation, and whether the user really asked to cancel.
"""

from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel, ValidationError
from twiggy_shared.vocabulary import Diet

from genie_agent.limits import Limits, stricter
from genie_agent.llm.base import ToolCall
from genie_agent.state import ConversationState, SeenDish
from genie_agent.swap import Swap

# The AI is never offered place_order. Only the user's own yes reaches it.
HIDDEN_TOOLS = frozenset({"place_order"})


class Blocked(Exception):
    """The call must not go ahead. The code and message are shown to the AI."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.data = {"code": code, "message": message, "details": {}}


class _CartArguments(BaseModel):
    dish_id: str
    quantity: int = 1


def checked_arguments(
    call: ToolCall,
    state: ConversationState,
    may_cancel: bool,
    swap: Swap | None = None,
    restaurant: str | None = None,
) -> dict[str, Any]:
    """The arguments to send, tightened to the chat's limits. Raises Blocked if not allowed."""
    if call.name in HIDDEN_TOOLS:
        raise Blocked("NOT_ALLOWED", "Only the user can place an order, by confirming the preview.")
    if call.name == "cancel_order" and not may_cancel:
        raise Blocked("NOT_ALLOWED", "The user has not asked to cancel. Ask them first.")
    if call.name == "search_restaurants":
        return _tightened_search(call.arguments, state.limits)
    if call.name == "add_to_cart":
        _check_dish(call.arguments, state, swap, restaurant)
    return call.arguments


def _tightened_search(arguments: dict[str, Any], limits: Limits) -> dict[str, Any]:
    tightened = dict(arguments)
    for name, limit in (("max_price", limits.max_total), ("max_eta_minutes", limits.max_eta_minutes)):
        asked = tightened.get(name)
        if limit and (not isinstance(asked, int | float) or asked > limit):
            tightened[name] = limit
    if limits.diet:
        asked_diet = tightened.get("diet")
        tightened["diet"] = stricter(limits.diet, Diet(asked_diet) if asked_diet in list(Diet) else None)
    if limits.avoid:
        asked_avoid = tightened.get("exclude_allergens")
        names = asked_avoid if isinstance(asked_avoid, list) else []
        tightened["exclude_allergens"] = sorted({*names, *limits.avoid})
    return tightened


def _check_dish(
    arguments: dict[str, Any], state: ConversationState, swap: Swap | None, restaurant: str | None
) -> None:
    try:
        wanted = _CartArguments.model_validate(arguments)
    except ValidationError:
        return  # The MCP server explains invalid arguments better.
    if wanted.quantity == 0:
        return
    dish = state.dishes.get(wanted.dish_id)
    if dish is None:
        # Stops invented ids, which could match a real but unwanted dish.
        raise Blocked("UNKNOWN_DISH", "Find this dish with search_restaurants or get_menu first.")
    if reasons := state.limits.conflicts(dish.veg_type, dish.jain_friendly, dish.allergens):
        raise Blocked("CHAT_LIMIT", f"The user ruled this out in the chat: it {' and '.join(reasons)}.")
    if swap and (problem := swap.problem(dish)):
        raise Blocked("NOT_A_SWAP", problem)
    if restaurant and dish.restaurant and restaurant.lower() not in dish.restaurant.lower():
        raise Blocked(
            "WRONG_RESTAURANT",
            f"The user asked for {restaurant}, but this dish is from {dish.restaurant}. If {restaurant} does "
            "not exist, say so, suggest similar_restaurants from a search for that name, and ask.",
        )


def remember_dishes(tool: str, data: dict[str, Any], state: ConversationState) -> None:
    if tool == "search_restaurants":
        dishes = [(dish, found["name"]) for found in data["restaurants"] for dish in found["matching_dishes"]]
    elif tool == "get_menu":
        dishes = [(dish, data["restaurant"]["name"]) for dish in data["dishes"]]
    else:
        return
    for dish, restaurant in dishes:
        state.dishes[dish["id"]] = SeenDish.model_validate(dish | {"restaurant": restaurant})


def remember_usual(usual: Sequence[dict[str, Any]], state: ConversationState) -> None:
    """The user has ordered these before, so the AI may add them without a search."""
    for entry in usual:
        state.dishes[entry["dish"]["id"]] = SeenDish.model_validate(
            entry["dish"] | {"restaurant": entry["restaurant_name"]}
        )


def mark_conflicts(menu: dict[str, Any], limits: Limits) -> None:
    """Mark dishes that break the chat's limits, like the server does for the profile."""
    for dish in menu["dishes"]:
        reasons = limits.conflicts(dish["veg_type"], dish["jain_friendly"], dish["allergens"])
        if reasons:
            dish["safe_for_you"] = False
            dish["unsafe_reasons"] = [*dish["unsafe_reasons"], *reasons]


def flag_cart(cart: dict[str, Any], state: ConversationState) -> dict[str, Any]:
    """The cart, with dishes that break the chat's limits marked like the server marks the profile's.
    The website then blocks its own Review button, which does not go through the chat."""
    items = []
    for item in cart["items"]:
        dish = state.dishes.get(item["dish_id"])
        reasons = state.limits.conflicts(dish.veg_type, dish.jain_friendly, dish.allergens) if dish else []
        known = item["unsafe_reasons"]
        items.append(item | {"unsafe_reasons": [*known, *(r for r in reasons if r not in known)]})
    return cart | {"items": items}


def hide_non_swaps(tool: str, data: dict[str, Any], swap: Swap | None) -> None:
    """While swapping, show the AI only dishes that can replace the old one."""
    if swap is None:
        return
    lists: list[tuple[dict[str, Any], str]] = []
    if tool == "get_menu":
        lists = [(data, "dishes")]
    elif tool == "search_restaurants":
        lists = [(found, "matching_dishes") for found in data["restaurants"]]
    hidden = 0
    for holder, key in lists:
        fitting = [d for d in holder[key] if swap.problem(SeenDish.model_validate(d)) is None]
        hidden += len(holder[key]) - len(fitting)
        holder[key] = fitting
    if hidden:
        what = " ".join(sorted(swap.called)) or "the old dish"
        milder = f" Use max_spice {swap.spice_below - 1}." if swap.spice_below else ""
        message = (
            f"{hidden} dishes are left out because they are no replacement for {what}. If none are left, "
            f"look for a different kind of dish, without {what} in the query.{milder}"
        )
        data["notices"] = [*data.get("notices", []), {"code": "NOT_A_SWAP", "message": message}]


def higher_total(total: int, limits: Limits) -> Limits | None:
    """The limits to use if the user accepts this cart total. None if it already fits.

    The AI may ask about the total before trying a preview, and a yes must count then too.
    The user still sees the real total in the preview before anything is ordered.
    """
    if not limits.max_total or total <= limits.max_total:
        return None
    return limits.model_copy(update={"max_total": total}, deep=True)


def check_preview(preview: dict[str, Any], state: ConversationState) -> None:
    """Stop an order that breaks a limit stated in chat, whatever the AI decided."""
    limits = state.limits
    for item in preview["items"]:
        dish = state.dishes.get(item["dish_id"])
        if dish is None:
            if limits.diet or limits.avoid:
                message = (
                    f"{item['name']} has not been checked. Call get_menu for this restaurant, then try again."
                )
                raise Blocked("UNKNOWN_DISH", message)
            continue
        if reasons := limits.conflicts(dish.veg_type, dish.jain_friendly, dish.allergens):
            raise Blocked("CHAT_LIMIT", f"{item['name']} {' and '.join(reasons)}. Remove it from the cart.")
    offered = limits.model_copy(deep=True)
    problems = []
    if limits.max_total and preview["total"] > limits.max_total:
        problems.append(f"the total is ₹{preview['total']}, above the ₹{limits.max_total} limit")
        offered.max_total = preview["total"]
    eta = preview["eta_minutes"]
    if limits.max_eta_minutes and eta and eta > limits.max_eta_minutes:
        problems.append(f"delivery takes {eta} minutes, above the {limits.max_eta_minutes} minute limit")
        offered.max_eta_minutes = eta
    if problems:
        state.offered_limits = offered
        raise Blocked(
            "CHAT_LIMIT",
            f"Not previewed: {' and '.join(problems)}. If you chose this dish or amount, find one that fits. "
            "If the user asked for exactly this, or nothing fits, leave the cart as it is, tell them the "
            "real numbers and ask whether that is fine.",
        )
