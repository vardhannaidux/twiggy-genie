"""Understands "swap the paneer for something less spicy".

Told only by the prompt, the AI kept choosing another size of the same dish. So code
works out what is being replaced, and the gate refuses anything that is not a real swap.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from genie_agent.state import SeenDish

_SWAP = re.compile(
    r"\b(?:swap|replace|exchange|change|switch)\s+(?P<old>[a-z ]+?)\s+(?:for|with|to|by)\s+(?P<new>.+)"
    r"|(?P<old_hi>[a-z]+)\s+k[ie]\s+jagah\s+(?P<new_hi>.+)",
    re.IGNORECASE,
)
_MILDER = re.compile(
    r"\b(?:less spicy|milder|mild|not (?:so|too|as) spicy|kam (?:teekha|spicy|mirch))\b", re.IGNORECASE
)
_POINTERS = {"it", "that", "this", "one", "dish", "item", "them", "isko", "iske", "uske"}
_IGNORED = {"the", "my", "a", "an", "and", "of", "with"}


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower())) - _IGNORED


def _without_size(name: str) -> str:
    return name.split(" (")[0].lower()


@dataclass(frozen=True)
class Swap:
    # Full names of the dishes being replaced, without sizes.
    names: frozenset[str]
    # What the user called it, such as "paneer". Empty if they said "it".
    called: frozenset[str]
    # The new dish must be milder than this.
    spice_below: int | None

    def problem(self, dish: SeenDish) -> str | None:
        """Why this dish is no replacement, or None if it is one."""
        if _without_size(dish.name) in self.names or self.called & _words(dish.name):
            what = " ".join(sorted(self.called)) or "that dish"
            return f"The user is replacing {what}. {dish.name} is the same thing. Choose a different dish."
        if self.spice_below is not None and dish.spice_level >= self.spice_below:
            return (
                f"The user wants it less spicy. Choose a dish with max_spice {max(0, self.spice_below - 1)}."
            )
        return None


def find_swap(
    text: str, cart_items: Iterable[Mapping[str, Any]], dishes: Mapping[str, SeenDish]
) -> Swap | None:
    """None if the message is not a swap of something in the cart, such as "change it to 3"."""
    found = _SWAP.search(text)
    if not found:
        return None
    old, new = _words(found["old"] or found["old_hi"]), found["new"] or found["new_hi"]
    if re.match(r"\s*\d", new):
        return None
    pointing = bool(old) and old <= _POINTERS
    replaced = [item for item in cart_items if pointing or old & _words(item["name"])]
    if not replaced:
        return None
    levels = [dishes[item["dish_id"]].spice_level for item in replaced if item["dish_id"] in dishes]
    return Swap(
        names=frozenset(_without_size(item["name"]) for item in replaced),
        # "Swap the paneer for another paneer dish" allows paneer again.
        called=frozenset(set() if pointing else old - _words(new)),
        # Nothing is milder than 0, so then any mild dish will do.
        spice_below=max(1, min(levels)) if levels and _MILDER.search(new) else None,
    )
