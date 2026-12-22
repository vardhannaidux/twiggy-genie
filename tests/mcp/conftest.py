"""Runs the deployed application on a real port, so tests use real HTTP."""

import os
import socket
import threading
import time
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager
from typing import Any

import httpx2
import pytest
import uvicorn
from commerce_api.seed import seed
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from sqlalchemy import Engine

from tests.conftest import DATASET

PUBLIC_HOST = "twiggy-test.onrender.com"


@pytest.fixture(scope="session")
def base_url(engine: Engine) -> Iterator[str]:
    seed(engine, DATASET)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    # DATABASE_URL already points at the test database (see the engine fixture).
    extra = {"COMMERCE_API_URL": url, "RENDER_EXTERNAL_HOSTNAME": PUBLIC_HOST, "EVAL_TOKEN_LIMIT": "100000"}
    before = {name: os.environ.get(name) for name in extra}
    os.environ.update(extra)
    from commerce_api.config import get_settings

    from deploy.app import create_app

    get_settings.cache_clear()
    server = uvicorn.Server(uvicorn.Config(create_app(), host="127.0.0.1", port=port, log_level="warning"))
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


@asynccontextmanager
async def connect(base_url: str, token: str, mode: str = "auto") -> AsyncIterator[Client]:
    headers = {"Authorization": f"Bearer {token}"}
    async with (
        httpx2.AsyncClient(headers=headers, timeout=30) as http,
        Client(streamable_http_client(f"{base_url}/mcp", http_client=http), mode=mode) as client,  # type: ignore[arg-type]
    ):
        yield client
