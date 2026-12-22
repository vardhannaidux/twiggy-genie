"""Sign-up, login, evaluation tokens and profiles."""

from fastapi import APIRouter, Request

from commerce_api.api.dependencies import BearerToken, CurrentUser, SessionDep, TokenTtl, limit_calls
from commerce_api.db.models import User
from commerce_api.schemas import (
    LoginRequest,
    MeResponse,
    ProfileInput,
    ProfileUpdate,
    SignupRequest,
    TokenResponse,
)
from commerce_api.services import accounts

router = APIRouter(prefix="/api", tags=["accounts"])


@router.post("/eval/token")
def create_eval_token(
    request: Request, body: ProfileInput, session: SessionDep, ttl: TokenTtl
) -> TokenResponse:
    """Create a fresh user with this profile and return a token for it."""
    limit_calls(request, "eval", request.app.state.settings.eval_token_limit)
    return TokenResponse(token=accounts.create_eval_user(session, body, ttl))


@router.post("/auth/signup", status_code=201)
def sign_up(request: Request, body: SignupRequest, session: SessionDep, ttl: TokenTtl) -> TokenResponse:
    limit_calls(request, "signup", request.app.state.settings.login_limit)
    return TokenResponse(token=accounts.sign_up(session, body, ttl))


@router.post("/auth/login")
def log_in(request: Request, body: LoginRequest, session: SessionDep, ttl: TokenTtl) -> TokenResponse:
    limit_calls(request, "login", request.app.state.settings.login_limit, body.email)
    return TokenResponse(token=accounts.log_in(session, body, ttl))


@router.post("/auth/logout", status_code=204)
def log_out(user: CurrentUser, token: BearerToken, session: SessionDep) -> None:
    """Revoke the token used for this request."""
    accounts.revoke_token(session, token)


@router.get("/me", response_model=MeResponse)
def read_me(user: CurrentUser) -> User:
    return user


@router.patch("/me/profile", response_model=MeResponse)
def update_profile(body: ProfileUpdate, user: CurrentUser, session: SessionDep) -> User:
    accounts.update_profile(session, user, body)
    return user
