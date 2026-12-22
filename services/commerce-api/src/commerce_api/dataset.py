"""Reads and validates the official dataset files."""

import hashlib
from datetime import time
from pathlib import Path
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator
from twiggy_shared.vocabulary import (
    PRICE_BAND_MAX,
    PRICE_BAND_MIN,
    SPICE_MAX,
    SPICE_MIN,
    Allergen,
    VegType,
)

Rating = Annotated[float, Field(ge=0, le=5)]


class DatasetError(Exception):
    """The dataset on disk is not the official one, or breaks our assumptions."""


class _Row(BaseModel):
    # A new or renamed column should stop the seed, not be dropped silently.
    model_config = ConfigDict(extra="forbid")


class RestaurantRow(_Row):
    id: Annotated[str, Field(pattern=r"^R\d{3}$")]
    name: str
    city: str
    cuisine: str
    description: str
    lat: Annotated[float, Field(ge=-90, le=90)]
    lng: Annotated[float, Field(ge=-180, le=180)]
    rating: Rating
    opens_at: time
    closes_at: time
    is_open: bool
    price_band: Annotated[int, Field(ge=PRICE_BAND_MIN, le=PRICE_BAND_MAX)]

    @model_validator(mode="before")
    @classmethod
    def split_open_hours(cls, row: dict[str, Any]) -> dict[str, Any]:
        row = dict(row)
        opens, separator, closes = str(row.pop("open_hours", "")).partition("-")
        if not separator:
            raise ValueError("open_hours must look like 10:00-23:00")
        return {**row, "opens_at": opens, "closes_at": closes}


class DishRow(_Row):
    id: Annotated[str, Field(pattern=r"^D\d{4}$")]
    restaurant_id: str
    name: str
    veg_type: VegType
    jain_friendly: bool
    spice_level: Annotated[int, Field(ge=SPICE_MIN, le=SPICE_MAX)]
    allergens: list[Allergen]
    price: Annotated[int, Field(gt=0)]
    prep_minutes: Annotated[int, Field(gt=0)]
    rating: Rating


def verify_checksums(dataset_dir: Path, sums_file: Path) -> None:
    """Refuse to continue if any official file was edited."""
    for line in sums_file.read_text(encoding="utf-8").splitlines():
        expected, name = line.split(maxsplit=1)
        path = dataset_dir / Path(name).name
        if not path.is_file():
            raise DatasetError(f"Missing dataset file: {path}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise DatasetError(f"{path.name} differs from the official file")


def load_restaurants(dataset_dir: Path) -> list[RestaurantRow]:
    data = (dataset_dir / "restaurants.json").read_bytes()
    return TypeAdapter(list[RestaurantRow]).validate_json(data)


def load_dishes(dataset_dir: Path) -> list[DishRow]:
    return TypeAdapter(list[DishRow]).validate_json((dataset_dir / "dishes.json").read_bytes())
