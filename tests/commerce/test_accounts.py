from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from commerce_api.db.models import AuthToken, User
from commerce_api.security import hash_token
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, update

BRIEF_EXAMPLE = {"diet": "veg", "allergens": ["peanuts"], "city": "Vijayawada", "budget": 500}


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def eval_token(client: TestClient, **changes: Any) -> str:
    response = client.post("/api/eval/token", json=BRIEF_EXAMPLE | changes)
    assert response.status_code == 200, response.text
    return response.json()["token"]


def me(client: TestClient, token: str) -> dict[str, Any]:
    response = client.get("/api/me", headers=auth(token))
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def signup() -> dict[str, Any]:
    return {"email": f"{uuid4().hex}@example.com", "password": "correct horse", "diet": "jain"}


def test_brief_example_returns_only_a_working_token(client: TestClient) -> None:
    response = client.post("/api/eval/token", json=BRIEF_EXAMPLE)
    assert response.status_code == 200
    assert list(response.json()) == ["token"]
    assert me(client, response.json()["token"])["profile"] == {
        "diet": "veg",
        "allergens": ["peanut"],
        "unverified_allergens": [],
        "city": "Vijayawada",
        "address": None,
        "budget": 500,
    }


def test_identical_requests_create_separate_users(client: TestClient) -> None:
    first, second = eval_token(client), eval_token(client)
    assert first != second
    assert me(client, first)["id"] != me(client, second)["id"]


def test_changing_one_profile_leaves_others_alone(client: TestClient) -> None:
    first, second = eval_token(client), eval_token(client)
    client.patch("/api/me/profile", json={"diet": "nonveg", "allergens": []}, headers=auth(first))
    assert me(client, first)["profile"]["diet"] == "nonveg"
    assert me(client, second)["profile"]["diet"] == "veg"
    assert me(client, second)["profile"]["allergens"] == ["peanut"]


def test_profile_without_budget_or_allergens(client: TestClient) -> None:
    response = client.post("/api/eval/token", json={"diet": "nonveg", "city": "Delhi"})
    profile = me(client, response.json()["token"])["profile"]
    assert (profile["allergens"], profile["budget"]) == ([], None)


def test_unknown_allergen_is_kept_and_flagged(client: TestClient) -> None:
    profile = me(client, eval_token(client, allergens=["sesame"]))["profile"]
    assert (profile["allergens"], profile["unverified_allergens"]) == ([], ["sesame"])


@pytest.mark.parametrize(
    "bad", [{"diet": "vegan"}, {"diet": None}, {"budget": 0}, {"budget": -5}, {"allergens": "peanut"}]
)
def test_bad_profiles_are_refused(client: TestClient, bad: dict[str, Any]) -> None:
    response = client.post("/api/eval/token", json=BRIEF_EXAMPLE | bad)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"]["fields"][0]["field"] == next(iter(bad))


def test_partial_update(client: TestClient) -> None:
    token = eval_token(client)
    updated = client.patch("/api/me/profile", json={"budget": None}, headers=auth(token)).json()
    assert updated["profile"]["budget"] is None
    assert updated["profile"]["allergens"] == ["peanut"]


@pytest.mark.parametrize("field", ["diet", "allergens"])
def test_safety_fields_cannot_be_cleared_with_null(client: TestClient, field: str) -> None:
    response = client.patch("/api/me/profile", json={field: None}, headers=auth(eval_token(client)))
    assert response.status_code == 422


@pytest.mark.parametrize(
    "headers", [{}, auth("twg_wrong"), auth(""), {"Authorization": "Basic abc"}, {"Authorization": "x"}]
)
def test_missing_or_wrong_token(client: TestClient, headers: dict[str, str]) -> None:
    response = client.get("/api/me", headers=headers)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_expired_token(client: TestClient, engine: Engine) -> None:
    token = eval_token(client)
    with engine.begin() as connection:
        connection.execute(
            update(AuthToken)
            .where(AuthToken.token_hash == hash_token(token))
            .values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
        )
    assert client.get("/api/me", headers=auth(token)).status_code == 401


def test_sign_up_log_in_and_log_out(client: TestClient, signup: dict[str, Any]) -> None:
    created = client.post("/api/auth/signup", json=signup)
    assert created.status_code == 201
    login = {"email": signup["email"].upper(), "password": signup["password"]}
    token = client.post("/api/auth/login", json=login).json()["token"]
    assert me(client, token)["id"] == me(client, created.json()["token"])["id"]

    assert client.post("/api/auth/logout", headers=auth(token)).status_code == 204
    assert client.get("/api/me", headers=auth(token)).status_code == 401
    # Logging out ends one session only.
    assert me(client, created.json()["token"])["email"] == signup["email"]


def test_duplicate_email(client: TestClient, signup: dict[str, Any]) -> None:
    client.post("/api/auth/signup", json=signup)
    response = client.post("/api/auth/signup", json=signup | {"email": signup["email"].upper()})
    assert (response.status_code, response.json()["error"]["code"]) == (409, "EMAIL_TAKEN")


def test_wrong_password_and_unknown_email_look_the_same(client: TestClient, signup: dict[str, Any]) -> None:
    client.post("/api/auth/signup", json=signup)
    wrong = client.post("/api/auth/login", json={"email": signup["email"], "password": "nope"})
    unknown = client.post("/api/auth/login", json={"email": f"x{signup['email']}", "password": "nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_rejected_password_is_not_echoed(client: TestClient, signup: dict[str, Any]) -> None:
    response = client.post("/api/auth/signup", json=signup | {"password": "hunter2"})
    assert response.status_code == 422
    assert "hunter2" not in response.text


def test_secrets_are_stored_only_as_hashes(
    client: TestClient, engine: Engine, signup: dict[str, Any]
) -> None:
    token = client.post("/api/auth/signup", json=signup).json()["token"]
    with engine.connect() as connection:
        password_hash = connection.scalar(select(User.password_hash).where(User.email == signup["email"]))
        hashes = connection.scalars(select(AuthToken.token_hash)).all()
    assert password_hash is not None and password_hash.startswith("$argon2id$")
    assert hash_token(token) in hashes and token.encode() not in hashes


def test_unknown_route_uses_the_error_shape(client: TestClient) -> None:
    assert client.get("/api/nope").json()["error"]["code"] == "NOT_FOUND"
