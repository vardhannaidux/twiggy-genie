"""What routes can ask for: a database session, the token and the current user."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from commerce_api.db.models import User
from commerce_api.errors import unauthenticated
from commerce_api.services import accounts
from commerce_api.services.context import Context

_bearer = HTTPBearer(auto_error=False, description="Token from sign-up, login or /api/eval/token")


def _session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


SessionDep = Annotated[Session, Depends(_session)]


def _token_ttl(request: Request) -> timedelta:
    return timedelta(days=request.app.state.settings.token_ttl_days)


TokenTtl = Annotated[timedelta, Depends(_token_ttl)]


def _bearer_token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> str:
    if credentials is None:
        raise unauthenticated()
    return credentials.credentials


BearerToken = Annotated[str, Depends(_bearer_token)]


def _current_user(token: BearerToken, session: SessionDep) -> User:
    """The only source of user identity. Routes never accept a user id from the client."""
    user = accounts.find_user_by_token(session, token)
    if user is None:
        raise unauthenticated()
    return user


CurrentUser = Annotated[User, Depends(_current_user)]


def _now() -> datetime:
    return datetime.now(UTC)


def _context(request: Request, user: CurrentUser, now: Annotated[datetime, Depends(_now)]) -> Context:
    return Context(user=user, now=now, settings=request.app.state.settings)


ContextDep = Annotated[Context, Depends(_context)]
