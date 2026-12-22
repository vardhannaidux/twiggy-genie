"""Users, their food profile and their access tokens."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, LargeBinary, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from twiggy_shared.vocabulary import Allergen, Diet

from commerce_api.db.base import Base, sql_values


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("is_eval OR (email IS NOT NULL AND password_hash IS NOT NULL)", name="can_log_in"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    # Stored in lower case. Evaluation users have neither email nor password.
    email: Mapped[str | None] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str | None] = mapped_column(Text)
    is_eval: Mapped[bool]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    profile: Mapped["Profile"] = relationship(back_populates="user", cascade="all, delete-orphan")


class Profile(Base):
    __tablename__ = "profiles"
    __table_args__ = (
        CheckConstraint(f"diet IN ({sql_values(Diet)})", name="diet"),
        CheckConstraint(f"allergens <@ ARRAY[{sql_values(Allergen)}]::text[]", name="allergens_known"),
        CheckConstraint("budget > 0", name="budget_positive"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    diet: Mapped[str] = mapped_column(String(20))
    allergens: Mapped[list[str]] = mapped_column(ARRAY(Text))
    # Allergens the dataset cannot represent. If any exist, no dish can be proven safe.
    unverified_allergens: Mapped[list[str]] = mapped_column(ARRAY(Text))
    budget: Mapped[int | None]  # whole rupees per order
    city: Mapped[str | None] = mapped_column(String(80))
    address: Mapped[str | None] = mapped_column(String(160))

    user: Mapped[User] = relationship(back_populates="profile")


class AuthToken(Base):
    __tablename__ = "auth_tokens"

    # SHA-256 of the token. The token itself is shown once and never stored.
    token_hash: Mapped[bytes] = mapped_column(LargeBinary(32), primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
