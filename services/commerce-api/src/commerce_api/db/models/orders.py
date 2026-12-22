"""Carts, confirmations and orders."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, LargeBinary, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from twiggy_shared.vocabulary import OrderStatus

from commerce_api.db.base import Base, sql_values
from commerce_api.db.models.catalogue import Dish, Restaurant

MAX_QUANTITY = 50


class Cart(Base):
    """One per user. Its row is also the lock that makes cart and order changes take turns."""

    __tablename__ = "carts"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    restaurant_id: Mapped[str | None] = mapped_column(ForeignKey("restaurants.id"))
    # Goes up on every change to the cart or profile, which voids earlier confirmations.
    version: Mapped[int] = mapped_column(default=1)

    restaurant: Mapped[Restaurant | None] = relationship()
    items: Mapped[list["CartItem"]] = relationship(
        cascade="all, delete-orphan", order_by="CartItem.added_at, CartItem.dish_id"
    )


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (CheckConstraint(f"quantity BETWEEN 1 AND {MAX_QUANTITY}", name="quantity"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("carts.user_id", ondelete="CASCADE"), primary_key=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"), primary_key=True)
    quantity: Mapped[int]
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    dish: Mapped[Dish] = relationship()


class Confirmation(Base):
    """Proof that a specific cart was previewed. Only the id's hash is stored."""

    __tablename__ = "confirmations"
    __table_args__ = (CheckConstraint("stage IN (1, 2)", name="stage"),)

    id_hash: Mapped[bytes] = mapped_column(LargeBinary(32), primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    cart_version: Mapped[int]
    total: Mapped[int]
    # 1 comes from a preview, 2 from asking again about a large or over-budget order.
    stage: Mapped[int]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(f"status IN ({sql_values(OrderStatus)})", name="status"),
        CheckConstraint("total > 0", name="total_positive"),
        Index("ix_orders_user_id_placed_at", "user_id", "placed_at"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"))
    # Unique: one confirmation can never produce two orders, even if our code is wrong.
    confirmation_hash: Mapped[bytes] = mapped_column(ForeignKey("confirmations.id_hash"), unique=True)
    status: Mapped[str] = mapped_column(String(20))
    total: Mapped[int]
    delivery_address: Mapped[str] = mapped_column(String(200))
    prep_minutes: Mapped[int]
    travel_minutes: Mapped[int]
    simulation_speed: Mapped[float]
    placed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    restaurant: Mapped[Restaurant] = relationship()
    items: Mapped[list["OrderItem"]] = relationship(
        cascade="all, delete-orphan", order_by="OrderItem.dish_id"
    )
    events: Mapped[list["OrderEvent"]] = relationship(cascade="all, delete-orphan", order_by="OrderEvent.at")


class OrderItem(Base):
    """Name and price are copied, so later menu changes do not rewrite history."""

    __tablename__ = "order_items"

    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    unit_price: Mapped[int]
    quantity: Mapped[int]


class OrderEvent(Base):
    __tablename__ = "order_events"

    # The key also stops a stage from being recorded twice.
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True)
    status: Mapped[str] = mapped_column(String(20), primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
