import json
from pathlib import Path

import pytest
from commerce_api.domain.normalise import (
    UnknownDietError,
    normalise_allergens,
    normalise_city,
    normalise_diet,
)
from twiggy_shared.vocabulary import Allergen

INTENTS = Path(__file__).resolve().parents[2] / "dataset/original/twiggy_genie_v1/intents.json"


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("veg", "veg"),
        ("Vegetarian", "veg"),
        ("non-veg", "nonveg"),
        ("NON_VEG", "nonveg"),
        ("nonveg", "nonveg"),
        (" Jain ", "jain"),
        ("eggetarian", "eggetarian"),
    ],
)
def test_diets(typed: str, expected: str) -> None:
    assert normalise_diet(typed) == expected


@pytest.mark.parametrize("typed", ["vegan", "keto", "", "not veg"])
def test_unsupported_diets_are_refused(typed: str) -> None:
    with pytest.raises(UnknownDietError):
        normalise_diet(typed)


@pytest.mark.parametrize(
    ("typed", "known", "unverified"),
    [
        (["peanuts"], ["peanut"], []),
        (["Tree-Nuts", "MILK"], ["dairy", "tree_nut"], []),
        (["nuts"], ["peanut", "tree_nut"], []),
        (["prawn", "shrimp"], ["shellfish"], []),
        (["seafood"], ["shellfish"], ["fish"]),
        (["Sesame", "soy"], ["soy"], ["sesame"]),
        (["none", ""], [], []),
    ],
)
def test_allergens(typed: list[str], known: list[str], unverified: list[str]) -> None:
    assert normalise_allergens(typed) == (known, unverified)


def test_every_dataset_allergen_maps_to_itself() -> None:
    for allergen in Allergen:
        assert normalise_allergens([allergen]) == ([allergen], [])


def test_every_official_intent_profile_is_understood() -> None:
    for intent in json.loads(INTENTS.read_text(encoding="utf-8")):
        profile = intent["profile"]
        assert normalise_diet(profile["diet"]) == profile["diet"]
        assert normalise_allergens(profile["allergens"]) == (sorted(profile["allergens"]), [])
        assert normalise_city(profile["city"]) == profile["city"]


def test_city_names() -> None:
    assert normalise_city("bangalore") == "Bengaluru"
    assert normalise_city("VIJAYAWADA") == "Vijayawada"
    assert normalise_city("  ") is None
