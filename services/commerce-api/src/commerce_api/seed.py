"""Loads the official dataset. Safe to run again: rows are upserted by id.

Usage: uv run twiggy-seed
"""

from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

from pydantic import BaseModel
from sqlalchemy import Connection, Engine, func, select
from sqlalchemy.dialects.postgresql import insert

from commerce_api.config import get_settings
from commerce_api.dataset import DatasetError, load_dishes, load_restaurants, verify_checksums
from commerce_api.db.base import Base
from commerce_api.db.models import Dish, Restaurant
from commerce_api.db.session import build_engine


class SeedCounts(NamedTuple):
    restaurants: int
    dishes: int


def _upsert(connection: Connection, model: type[Base], rows: Sequence[BaseModel]) -> int:
    """Insert or update the rows, then return how many the table holds."""
    statement = insert(model)
    changes = {c.name: statement.excluded[c.name] for c in model.__table__.columns if not c.primary_key}
    connection.execute(
        statement.on_conflict_do_update(index_elements=["id"], set_=changes),
        [row.model_dump() for row in rows],
    )
    stored = connection.scalar(select(func.count()).select_from(model)) or 0
    if stored != len(rows):
        raise DatasetError(f"{model.__tablename__}: {stored} rows stored, {len(rows)} in the dataset")
    return stored


def seed(engine: Engine, dataset_dir: Path) -> SeedCounts:
    verify_checksums(dataset_dir, dataset_dir.parent.parent / "SHA256SUMS")
    restaurants, dishes = load_restaurants(dataset_dir), load_dishes(dataset_dir)
    # One transaction: a failure leaves the previous catalogue untouched.
    with engine.begin() as connection:
        return SeedCounts(
            restaurants=_upsert(connection, Restaurant, restaurants),
            dishes=_upsert(connection, Dish, dishes),
        )


def main() -> None:
    settings = get_settings()
    counts = seed(build_engine(settings.database_url.get_secret_value()), settings.dataset_dir)
    print(f"Seeded {counts.restaurants} restaurants and {counts.dishes} dishes.")


if __name__ == "__main__":
    main()
