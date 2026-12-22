"""Checks every tool call the AI asks for, before it reaches the MCP server.

The Commerce API protects the saved profile. This gate adds what only the chat
knows: limits stated in conversation, and whether the user really asked to cancel.
"""

from typing import Any

from pydantic import BaseModel, ValidationError
from twiggy_shared.vocabulary import Diet

from genie_agent.limits import Limits, stricter
from genie_agent.llm.base import ToolCall
from genie_agent.state import ConversationState, SeenDish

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


def checked_arguments(call: ToolCall, state: ConversationState, may_cancel: bool) -> dict[str, Any]:
    """The arguments to send, tightened to the chat's limits. Raises Blocked if not allowed."""
    if call.name in HIDDEN_TOOLS:
        raise Blocked("NOT_ALLOWED", "Only the user can place an order, by confirming the preview.")
    if call.name == "cancel_order" and not may_cancel:
        raise Blocked("NOT_ALLOWED", "The user has not asked to cancel. Ask them first.")
    if call.name == "search_restaurants":
        return _tightened_search(call.arguments, state.limits)
    if call.name == "add_to_cart":
        _check_dish(call.arguments, state)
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


def _check_dish(arguments: dict[str, Any], state: ConversationState) -> None:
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


def remember_dishes(tool: str, data: dict[str, Any], state: ConversationState) -> None:
    if tool == "search_restaurants":
        dishes = [dish for restaurant in data["restaurants"] for dish in restaurant["matching_dishes"]]
    elif tool == "get_menu":
        dishes = data["dishes"]
    else:
        return
    for dish in dishes:
        state.dishes[dish["id"]] = SeenDish.model_validate(dish)


def mark_conflicts(menu: dict[str, Any], limits: Limits) -> None:
    """Mark dishes that break the chat's limits, like the server does for the profile."""
    for dish in menu["dishes"]:
        reasons = limits.conflicts(dish["veg_type"], dish["jain_friendly"], dish["allergens"])
        if reasons:
            dish["safe_for_you"] = False
            dish["unsafe_reasons"] = [*dish["unsafe_reasons"], *reasons]


def check_preview(preview: dict[str, Any], state: ConversationState) -> None:
    """Stop an order that breaks a limit stated in chat, whatever the AI decided."""
    limits = state.limits
    for item in preview["items"]:
        dish = state.dishes.get(item["dish_id"])
        if dish and (reasons := limits.conflicts(dish.veg_type, dish.jain_friendly, dish.allergens)):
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
