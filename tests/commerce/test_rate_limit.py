from collections.abc import Iterator

import pytest
from commerce_api.config import Settings
from commerce_api.errors import ApiError
from commerce_api.main import create_app
from commerce_api.rate_limit import RateLimiter
from fastapi.testclient import TestClient
from sqlalchemy import Engine


def test_window_slides_and_keys_are_separate() -> None:
    now = 0.0
    limiter = RateLimiter(clock=lambda: now)
    limiter.check("a", 2)
    now = 30
    limiter.check("a", 2)
    limiter.check("b", 2)
    with pytest.raises(ApiError) as refused:
        limiter.check("a", 2)
    assert (refused.value.status, refused.value.details) == (429, {"retry_after": 31})
    now = 60  # the first call has aged out, the second has not
    limiter.check("a", 2)
    with pytest.raises(ApiError):
        limiter.check("a", 2)


@pytest.fixture
def strict(engine: Engine) -> Iterator[TestClient]:
    url = engine.url.render_as_string(hide_password=False)
    with TestClient(create_app(Settings(database_url=url, login_limit=3, eval_token_limit=2))) as client:
        yield client


def test_password_guessing_is_stopped(strict: TestClient) -> None:
    body = {"email": "victim@example.com", "password": "guess"}
    codes = [strict.post("/api/auth/login", json=body).status_code for _ in range(4)]
    assert codes == [401, 401, 401, 429]


def test_eval_tokens_are_limited(strict: TestClient) -> None:
    codes = [strict.post("/api/eval/token", json={"diet": "veg"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
