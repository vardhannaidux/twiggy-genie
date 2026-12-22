from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from commerce_api.api.dependencies import _now
from commerce_api.config import Settings
from commerce_api.main import create_app
from commerce_api.seed import seed
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import Engine

from tests.conftest import DATASET


@pytest.fixture(scope="session")
def client(engine: Engine) -> Iterator[TestClient]:
    seed(engine, DATASET)
    url = engine.url.render_as_string(hide_password=False)
    with TestClient(
        create_app(Settings(database_url=url, eval_token_limit=100_000, login_limit=100_000)),
        raise_server_exceptions=False,
    ) as client:
        yield client


@dataclass
class Clock:
    now: datetime

    def advance(self, **delta: float) -> None:
        self.now += timedelta(**delta)


@pytest.fixture
def clock(client: TestClient) -> Iterator[Clock]:
    """Starts at 13:00 IST today, when every all-day restaurant is serving."""
    clock = Clock(datetime.now(UTC).replace(hour=7, minute=30, second=0, microsecond=0))
    client.app.dependency_overrides[_now] = lambda: clock.now
    yield clock
    client.app.dependency_overrides.clear()


@dataclass
class ApiUser:
    client: TestClient
    token: str

    def call(self, method: str, path: str, **kwargs: Any) -> Response:
        return self.client.request(method, path, headers={"Authorization": f"Bearer {self.token}"}, **kwargs)

    def ok(self, method: str, path: str, **kwargs: Any) -> Any:
        response = self.call(method, path, **kwargs)
        assert response.status_code == 200, response.text
        return response.json()

    def error(self, method: str, path: str, **kwargs: Any) -> str:
        response = self.call(method, path, **kwargs)
        assert response.status_code >= 400, response.text
        return response.json()["error"]["code"]

    def add(self, dish_id: str, quantity: int = 1, **extra: Any) -> Any:
        return self.ok("POST", "/api/cart/items", json={"dish_id": dish_id, "quantity": quantity, **extra})

    def add_error(self, dish_id: str, quantity: int = 1, **extra: Any) -> str:
        return self.error("POST", "/api/cart/items", json={"dish_id": dish_id, "quantity": quantity, **extra})

    def preview(self) -> Any:
        return self.ok("POST", "/api/orders/preview")

    def place(self, confirmation_id: str) -> Any:
        return self.ok("POST", "/api/orders", json={"confirmation_id": confirmation_id})

    def place_error(self, confirmation_id: str) -> str:
        return self.error("POST", "/api/orders", json={"confirmation_id": confirmation_id})


@pytest.fixture
def make_user(client: TestClient) -> Callable[..., ApiUser]:
    def make(diet: str = "nonveg", city: str = "Bengaluru", **profile: Any) -> ApiUser:
        response = client.post("/api/eval/token", json={"diet": diet, "city": city, **profile})
        assert response.status_code == 200, response.text
        return ApiUser(client, response.json()["token"])

    return make
