from uuid import uuid4

from alembic import command
from alembic.config import Config
from commerce_api.config import get_settings
from commerce_api.db.session import build_engine
from pytest import MonkeyPatch
from sqlalchemy import Engine, inspect, text


def test_models_and_migrations_agree(engine: Engine, alembic_config: Config) -> None:
    command.check(alembic_config)


def test_downgrade_and_upgrade(engine: Engine, alembic_config: Config, monkeypatch: MonkeyPatch) -> None:
    """Uses its own database, so other tests keep their data."""
    name = f"roundtrip_{uuid4().hex}"
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        connection.execute(text(f"CREATE DATABASE {name}"))
    url = engine.url.set(database=name).render_as_string(hide_password=False)
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    other = build_engine(url)
    try:
        command.upgrade(alembic_config, "head")
        command.downgrade(alembic_config, "base")
        assert inspect(other).get_table_names() == ["alembic_version"]
        command.upgrade(alembic_config, "head")
        assert {"restaurants", "dishes"} <= set(inspect(other).get_table_names())
    finally:
        other.dispose()
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
            connection.execute(text(f"DROP DATABASE {name}"))
        monkeypatch.undo()
        get_settings.cache_clear()
