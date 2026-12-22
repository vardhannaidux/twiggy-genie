"""Shared fixtures. Tests run on real PostgreSQL, because the code relies on its features."""

import os
import socket
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx2
import pixeltable_pgserver
import pytest
import uvicorn
from alembic import command
from alembic.config import Config
from commerce_api.config import Settings, get_settings
from commerce_api.db.session import build_engine
from commerce_api.seed import seed
from sqlalchemy import Engine, create_engine, make_url, text

from tests.scripted_model import ScriptedModel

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


PUBLIC_HOST = "twiggy-test.onrender.com"


@pytest.fixture(scope="session")
def scripted_model() -> ScriptedModel:
    return ScriptedModel()


@pytest.fixture(scope="session")
def base_url(engine: Engine, scripted_model: ScriptedModel) -> Iterator[str]:
    """The deployed application on a real port, so tests use real HTTP. Only the AI is scripted."""
    seed(engine, DATASET)
    command.upgrade(Config(ROOT / "services/genie-agent/alembic.ini"), "head")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    # DATABASE_URL already points at the test database (see the engine fixture).
    extra = {"COMMERCE_API_URL": url, "RENDER_EXTERNAL_HOSTNAME": PUBLIC_HOST, "EVAL_TOKEN_LIMIT": "100000"}
    before = {name: os.environ.get(name) for name in extra}
    os.environ.update(extra)
    from deploy.app import create_app

    get_settings.cache_clear()
    server = uvicorn.Server(
        uvicorn.Config(create_app(scripted_model), host="127.0.0.1", port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 15
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.05)
    assert server.started
    yield url
    server.should_exit = True
    thread.join(timeout=10)
    for name, value in before.items():
        if value is None:
            os.environ.pop(name)
        else:
            os.environ[name] = value
    get_settings.cache_clear()


@pytest.fixture
def new_token(base_url: str) -> Callable[..., str]:
    def make(**profile: Any) -> str:
        body = {"diet": "nonveg", "city": "Bengaluru"} | profile
        response = httpx2.post(f"{base_url}/api/eval/token", json=body)
        assert response.status_code == 200, response.text
        return response.json()["token"]

    return make
