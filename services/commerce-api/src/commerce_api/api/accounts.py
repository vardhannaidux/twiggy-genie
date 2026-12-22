"""Sign-up, login, evaluation tokens and profiles."""

from fastapi import APIRouter

from commerce_api.api.dependencies import BearerToken, CurrentUser, SessionDep, TokenTtl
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
def create_eval_token(body: ProfileInput, session: SessionDep, ttl: TokenTtl) -> TokenResponse:
    """Create a fresh user with this profile and return a token for it."""
    return TokenResponse(token=accounts.create_eval_user(session, body, ttl))


@router.post("/auth/signup", status_code=201)
def sign_up(body: SignupRequest, session: SessionDep, ttl: TokenTtl) -> TokenResponse:
    return TokenResponse(token=accounts.sign_up(session, body, ttl))


@router.post("/auth/login")
def log_in(body: LoginRequest, session: SessionDep, ttl: TokenTtl) -> TokenResponse:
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
