"""Turns what people type into the dataset's vocabulary.

Anything not recognised is reported, never guessed: a wrong guess here would
switch off a safety check without anyone noticing.
"""

import re
from collections.abc import Iterable
from typing import NamedTuple

from twiggy_shared.vocabulary import Allergen, Diet

_DIETS = {
    "veg": Diet.VEG,
    "vegetarian": Diet.VEG,
    "pure veg": Diet.VEG,
    "eggetarian": Diet.EGGETARIAN,
    "egg": Diet.EGGETARIAN,
    "jain": Diet.JAIN,
    "nonveg": Diet.NONVEG,
    "non veg": Diet.NONVEG,
    "non vegetarian": Diet.NONVEG,
    "nonvegetarian": Diet.NONVEG,
}

_ALLERGEN_WORDS: dict[Allergen, str] = {
    Allergen.DAIRY: (
        "dairy, milk, lactose, cheese, paneer, butter, ghee, curd, yogurt, yoghurt, cream, doodh, dahi"
    ),
    Allergen.EGG: "egg, eggs, anda, ande",
    Allergen.GLUTEN: "gluten, wheat, maida, gehu",
    Allergen.PEANUT: "peanut, peanuts, groundnut, groundnuts, mungfali, moongfali, moongphali, singdana",
    Allergen.SHELLFISH: "shellfish, prawn, prawns, shrimp, shrimps, crab, crabs, lobster, lobsters, jhinga",
    Allergen.SOY: "soy, soya, soybean, soybeans",
    Allergen.TREE_NUT: (
        "tree nut, tree nuts, cashew, cashews, almond, almonds, walnut, walnuts, pistachio, pistachios, "
        "kaju, badam, akhrot, pista"
    ),
}
_ALLERGENS = {
    word: frozenset({allergen}) for allergen, words in _ALLERGEN_WORDS.items() for word in words.split(", ")
}
# "Nuts" is ambiguous, so it covers both kinds.
_ALLERGENS |= dict.fromkeys(("nut", "nuts"), frozenset({Allergen.PEANUT, Allergen.TREE_NUT}))
_NO_ALLERGEN = {"", "none", "no", "nil", "na", "n/a"}

_CITIES = {
    "bangalore": "Bengaluru",
    "bombay": "Mumbai",
    "madras": "Chennai",
    "new delhi": "Delhi",
    "poona": "Pune",
}


class UnknownDietError(ValueError):
    """The diet is not one of the supported ones."""


class AllergenMatch(NamedTuple):
    known: list[str]
    unverified: list[str]


def _key(text: str) -> str:
    return re.sub(r"[\s_-]+", " ", text).strip().lower()


def normalise_diet(text: str) -> Diet:
    try:
        return _DIETS[_key(text)]
    except KeyError:
        raise UnknownDietError(f"Diet must be one of: {', '.join(Diet)}") from None


def normalise_allergens(names: Iterable[str]) -> AllergenMatch:
    known: set[Allergen] = set()
    unverified: set[str] = set()
    for name in names:
        key = _key(name)
        if key in _ALLERGENS:
            known |= _ALLERGENS[key]
        elif key == "seafood":
            # Covers shellfish, but also fish, which the dataset does not record.
            known.add(Allergen.SHELLFISH)
            unverified.add("fish")
        elif key not in _NO_ALLERGEN:
            unverified.add(key)
    return AllergenMatch(sorted(known), sorted(unverified))


def normalise_city(name: str) -> str | None:
    key = _key(name)
    return _CITIES.get(key, key.title()) or None
