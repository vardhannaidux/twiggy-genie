"""Accounts, tokens and profiles."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload
from twiggy_shared.normalise import normalise_allergens

from commerce_api.db.models import AuthToken, Profile, User
from commerce_api.errors import ApiError
from commerce_api.schemas import LoginRequest, ProfileInput, ProfileUpdate, SignupRequest
from commerce_api.security import hash_password, hash_token, new_token, password_matches
from commerce_api.services.carts import lock_cart


def _new_profile(data: ProfileInput) -> Profile:
    allergens = normalise_allergens(data.allergens)
    return Profile(
        diet=data.diet,
        allergens=allergens.known,
        unverified_allergens=allergens.unverified,
        city=data.city,
        address=data.address,
        budget=data.budget,
    )


def _issue_token(session: Session, user: User, ttl: timedelta) -> str:
    token = new_token()
    session.add(AuthToken(token_hash=hash_token(token), user_id=user.id, expires_at=datetime.now(UTC) + ttl))
    return token


def create_eval_user(session: Session, data: ProfileInput, ttl: timedelta) -> str:
    """Always a new user, so evaluation runs never share a cart or orders."""
    user = User(is_eval=True, profile=_new_profile(data))
    session.add(user)
    session.flush()
    token = _issue_token(session, user, ttl)
    session.commit()
    return token


def sign_up(session: Session, data: SignupRequest, ttl: timedelta) -> str:
    user = User(
        email=data.email,
        password_hash=hash_password(data.password.get_secret_value()),
        is_eval=False,
        profile=_new_profile(data),
    )
    session.add(user)
    try:
        session.flush()
    except IntegrityError as error:
        # Rely on the unique constraint: checking first would leave a gap in
        # which two sign-ups could both pass.
        session.rollback()
        if "uq_users_email" not in str(error.orig):
            raise
        raise ApiError(409, "EMAIL_TAKEN", "An account with this email already exists.") from None
    token = _issue_token(session, user, ttl)
    session.commit()
    return token


def log_in(session: Session, data: LoginRequest, ttl: timedelta) -> str:
    user = session.scalar(select(User).where(User.email == data.email))
    if (
        not password_matches(data.password.get_secret_value(), user.password_hash if user else None)
        or not user
    ):
        raise ApiError(401, "INVALID_CREDENTIALS", "Email or password is incorrect.")
    token = _issue_token(session, user, ttl)
    session.commit()
    return token


def find_user_by_token(session: Session, token: str) -> User | None:
    return session.scalar(
        select(User)
        .join(AuthToken, AuthToken.user_id == User.id)
        .where(
            AuthToken.token_hash == hash_token(token),
            AuthToken.revoked_at.is_(None),
            AuthToken.expires_at > datetime.now(UTC),
        )
        .options(joinedload(User.profile))
    )


def revoke_token(session: Session, token: str) -> None:
    session.execute(
        update(AuthToken)
        .where(AuthToken.token_hash == hash_token(token))
        .values(revoked_at=datetime.now(UTC))
    )
    session.commit()


def update_profile(session: Session, user: User, changes: ProfileUpdate) -> None:
    fields = changes.model_dump(exclude_unset=True)
    if "allergens" in fields:
        allergens = normalise_allergens(fields.pop("allergens"))
        fields |= {"allergens": allergens.known, "unverified_allergens": allergens.unverified}
    # Taking the cart lock and raising its version voids any open confirmation, so an
    # order previewed under the old profile cannot be placed under the new one.
    lock_cart(session, user.id).version += 1
    for name, value in fields.items():
        setattr(user.profile, name, value)
    session.commit()
