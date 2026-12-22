"""Shorter versions of tool results for the AI, and the texts that code writes itself.

Order summaries are written here, from the server's own numbers, so the AI
cannot misstate a price before the user agrees to it.
"""

from collections.abc import Sequence
from typing import Any

_DISH_FIELDS = ("id", "name", "price", "veg_type", "spice_level", "allergens", "rating", "eta_minutes")


def _pick(source: dict[str, Any], *names: str) -> dict[str, Any]:
    return {name: source[name] for name in names if source.get(name) not in (None, [], "")}


def dish_for_model(dish: dict[str, Any]) -> dict[str, Any]:
    return _pick(dish, *_DISH_FIELDS)


def for_model(tool: str, data: dict[str, Any]) -> dict[str, Any]:
    if tool == "search_restaurants":
        return {
            "restaurants": [
                _pick(
                    r, "id", "name", "cuisine", "rating", "min_eta_minutes", "matching_dish_count", "is_open"
                )
                | {"dishes": [_pick(d, *_DISH_FIELDS) for d in r["matching_dishes"]]}
                for r in data["restaurants"]
            ],
            **_pick(
                data, "total", "hidden_unsafe_dishes", "hidden_reasons", "similar_restaurants", "notices"
            ),
        }
    if tool == "get_menu":
        safe = [d for d in data["dishes"] if d["safe_for_you"]]
        unsafe = [d for d in data["dishes"] if not d["safe_for_you"]]
        return {
            "restaurant": _pick(data["restaurant"], "id", "name", "cuisine", "rating", "is_open"),
            "dishes": [_pick(d, *_DISH_FIELDS) for d in safe],
            "not_allowed_for_user": [_pick(d, "name", "unsafe_reasons") for d in unsafe],
            **_pick(data, "notices"),
        }
    if tool in {"add_to_cart", "view_cart"}:
        return cart_for_model(data)
    return data


def cart_for_model(cart: dict[str, Any]) -> dict[str, Any]:
    return {
        "restaurant": _pick(cart["restaurant"], "id", "name") if cart["restaurant"] else None,
        "items": [
            _pick(i, "dish_id", "name", "unit_price", "quantity", "line_total", "unsafe_reasons")
            for i in cart["items"]
        ],
        **_pick(cart, "total", "eta_minutes", "notices"),
    }


def public_preview(preview: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in preview.items() if key != "confirmation_id"}


def _lines(items: list[dict[str, Any]]) -> str:
    return "\n".join(f"- {i['quantity']} × {i['name']} (₹{i['unit_price'] * i['quantity']})" for i in items)


def _notes(notices: list[dict[str, Any]]) -> str:
    return "".join(f"\n\n{notice['message']}" for notice in notices)


def preview_text(preview: dict[str, Any]) -> str:
    eta = f"\n\nArrives in about {preview['eta_minutes']} minutes." if preview["eta_minutes"] else ""
    return (
        f"Here is your order from **{preview['restaurant']['name']}**:\n\n{_lines(preview['items'])}\n\n"
        f"**Total: ₹{preview['total']}**\n\nDelivery to: {preview['delivery_address']}{eta}"
        f"{_notes(preview['notices'])}\n\nShall I place it? Press Confirm or reply yes."
    )


def removed_text(items: Sequence[dict[str, Any]], language: str) -> str:
    dishes = ", ".join(f"{item['name']} ({' and '.join(item['unsafe_reasons'])})" for item in items)
    if language.startswith("Hinglish"):
        return f"Maine cart se ye hata diya: {dishes}."
    return f"I took this out of your cart: {dishes}."


def save_allergy_text(allergens: Sequence[str], language: str) -> str:
    names = ", ".join(name.replace("_", " ") for name in allergens)
    if language.startswith("Hinglish"):
        return f"Is chat mein {names} avoid karunga. Ise profile mein save karein, taaki har jagah lagu ho."
    return f"I will avoid {names} in this chat. Save it in your profile so that it applies everywhere."


def reconfirm_text(result: dict[str, Any]) -> str:
    return (
        f"I need a second yes for this one.{_notes(result['reasons'])}\n\n"
        f"The total is **₹{result['total']}**. Are you sure? Press Confirm or reply yes."
    )


def placed_text(order: dict[str, Any]) -> str:
    return (
        f"Order placed with **{order['restaurant_name']}**. Total ₹{order['total']}, arriving in about "
        f"{order['eta_minutes']} minutes. You can cancel until the kitchen starts cooking."
    )
