"""Shared fixtures. Tests run on real PostgreSQL, because the code relies on its features."""

import os
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pixeltable_pgserver
import pytest
from alembic import command
from alembic.config import Config
from commerce_api.config import Settings, get_settings
from commerce_api.db.session import build_engine
from sqlalchemy import Engine, create_engine, make_url, text

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset/original/twiggy_genie_v1"


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    """A new, empty database for this run, dropped afterwards.

    The server's files are kept in .cache because creating them is slow. It never
    uses DATABASE_URL, so tests cannot touch real data.
    """
    data_dir = ROOT / ".cache/test-postgres"
    data_dir.mkdir(parents=True, exist_ok=True)
    server = pixeltable_pgserver.get_server(data_dir, cleanup_mode="stop")
    name = f"test_{uuid4().hex}"
    admin = create_engine(
        make_url(server.get_uri()).set(drivername="postgresql+psycopg"), isolation_level="AUTOCOMMIT"
    )
    try:
        with admin.connect() as connection:
            connection.execute(text(f"CREATE DATABASE {name}"))
        yield admin.url.set(database=name).render_as_string(hide_password=False)
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
    finally:
        admin.dispose()
        server.cleanup()


@pytest.fixture(scope="session")
def alembic_config(database_url: str) -> Iterator[Config]:
    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = database_url
    get_settings.cache_clear()
    yield Config(ROOT / "services/commerce-api/alembic.ini")
    if previous is None:
        del os.environ["DATABASE_URL"]
    else:
        os.environ["DATABASE_URL"] = previous
    get_settings.cache_clear()


@pytest.fixture(scope="session")
def engine(alembic_config: Config, database_url: str) -> Iterator[Engine]:
    command.upgrade(alembic_config, "head")
    engine = build_engine(Settings(database_url=database_url).database_url.get_secret_value())
    yield engine
    engine.dispose()
