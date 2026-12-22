import pytest
from commerce_api.config import Settings
from commerce_api.main import create_app
from fastapi.testclient import TestClient
from pydantic import ValidationError


def test_healthz_needs_no_database() -> None:
    response = TestClient(create_app()).get("/healthz")
    assert (response.status_code, response.json()) == (200, {"status": "ok"})


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_database_url_gets_driver_and_stays_secret(scheme: str) -> None:
    settings = Settings(database_url=f"{scheme}://u:hunter2@h/db")
    assert settings.database_url.get_secret_value() == "postgresql+psycopg://u:hunter2@h/db"
    assert "hunter2" not in repr(settings)


def test_other_databases_are_refused() -> None:
    with pytest.raises(ValidationError, match="PostgreSQL"):
        Settings(database_url="sqlite:///x.db")
