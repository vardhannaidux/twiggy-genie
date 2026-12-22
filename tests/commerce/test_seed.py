"""The database must hold exactly what the organisers shipped."""

import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from commerce_api.dataset import DatasetError
from commerce_api.db.models import Dish, Restaurant
from commerce_api.seed import seed
from sqlalchemy import Engine, select, text, update
from sqlalchemy.exc import IntegrityError

DATASET = Path(__file__).resolve().parents[2] / "dataset/original/twiggy_genie_v1"


def stored(engine: Engine, model: type[Dish] | type[Restaurant]) -> list[dict[str, Any]]:
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(select(model.__table__).order_by("id")).mappings()]


@pytest.fixture(scope="module", autouse=True)
def seeded(engine: Engine) -> None:
    assert seed(engine, DATASET) == (120, 3000)


def test_dishes_match_source_field_by_field(engine: Engine) -> None:
    assert stored(engine, Dish) == json.loads((DATASET / "dishes.json").read_text(encoding="utf-8"))


def test_restaurants_match_source_field_by_field(engine: Engine) -> None:
    rows = stored(engine, Restaurant)
    for row in rows:
        row["open_hours"] = f"{row.pop('opens_at'):%H:%M}-{row.pop('closes_at'):%H:%M}"
    assert rows == json.loads((DATASET / "restaurants.json").read_text(encoding="utf-8"))


def test_rerun_changes_nothing(engine: Engine) -> None:
    before = stored(engine, Restaurant), stored(engine, Dish)
    seed(engine, DATASET)
    assert (stored(engine, Restaurant), stored(engine, Dish)) == before


def test_rerun_repairs_a_changed_row(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(update(Dish).where(Dish.id == "D0010").values(allergens=[]))
    seed(engine, DATASET)
    with engine.connect() as connection:
        assert connection.scalar(select(Dish.allergens).where(Dish.id == "D0010")) == ["peanut"]


def test_edited_dataset_is_refused(engine: Engine, tmp_path: Path) -> None:
    copy = tmp_path / "original/twiggy_genie_v1"
    shutil.copytree(DATASET, copy)
    shutil.copy(DATASET.parents[1] / "SHA256SUMS", tmp_path)
    dishes = copy / "dishes.json"
    dishes.write_bytes(dishes.read_bytes().replace(b'"peanut"', b'"soy"', 1))
    with pytest.raises(DatasetError, match=r"dishes\.json differs"):
        seed(engine, copy)


@pytest.mark.parametrize(
    ("change", "constraint"),
    [
        ("allergens = ARRAY['peanuts']", "allergens_known"),
        ("veg_type = 'vegan', jain_friendly = false", "veg_type"),
        ("veg_type = 'egg', jain_friendly = true", "jain_is_veg"),
        ("spice_level = 6", "spice_level"),
        ("price = 0", "price_positive"),
        ("restaurant_id = 'R999'", "restaurant_id"),
    ],
)
def test_database_rejects_unsafe_values(engine: Engine, change: str, constraint: str) -> None:
    with pytest.raises(IntegrityError, match=constraint), engine.begin() as connection:
        connection.execute(text(f"UPDATE dishes SET {change} WHERE id = 'D0001'"))  # noqa: S608
