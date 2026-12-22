"""Decides whether a dish may be served to someone. The only place that does.

The rule is an allow-list: a dish is safe only if every check passes. Unknown
values fail.
"""

from dataclasses import dataclass, field
from typing import Protocol

from twiggy_shared.vocabulary import Allergen, Diet, VegType

_ALLOWED: dict[str, frozenset[str]] = {
    Diet.VEG: frozenset({VegType.VEG}),
    Diet.EGGETARIAN: frozenset({VegType.VEG, VegType.EGG}),
    Diet.JAIN: frozenset({VegType.VEG}),
    Diet.NONVEG: frozenset(VegType),
}


class DishFacts(Protocol):
    veg_type: str
    jain_friendly: bool
    allergens: list[str]


@dataclass(frozen=True)
class FoodRules:
    diet: str
    allergens: frozenset[str] = frozenset()
    unverified_allergens: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Conflict:
    code: str
    message: str
    allergens: list[str] = field(default_factory=list)


def find_conflicts(dish: DishFacts, rules: FoodRules) -> list[Conflict]:
    """Every reason this dish is not allowed. An empty list means it is."""
    conflicts = []
    if dish.veg_type not in _ALLOWED.get(rules.diet, frozenset()):
        conflicts.append(Conflict("DIET_CONFLICT", f"is {dish.veg_type}, but the diet is {rules.diet}"))
    elif rules.diet == Diet.JAIN and dish.jain_friendly is not True:
        conflicts.append(Conflict("DIET_CONFLICT", "is not marked Jain-friendly"))

    listed = sorted(rules.allergens & set(dish.allergens))
    if listed:
        conflicts.append(Conflict("ALLERGEN_CONFLICT", f"contains {', '.join(listed)}", listed))

    if unknown_labels := sorted(set(dish.allergens) - set(Allergen)):
        conflicts.append(
            Conflict("ALLERGEN_UNVERIFIABLE", f"has unknown allergen labels: {', '.join(unknown_labels)}")
        )
    if rules.unverified_allergens:
        names = sorted(rules.unverified_allergens)
        conflicts.append(
            Conflict(
                "ALLERGEN_UNVERIFIABLE",
                f"cannot be checked for {', '.join(names)}, because our data does not record it",
                names,
            )
        )
    return conflicts
