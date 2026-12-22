"""Catalogue tables. Ids are the dataset's own, because graders refer to them.

The CHECK constraints repeat rules the seeder already validates. That is
deliberate: guardrails trust these columns, so bad values must be impossible
however a row gets written.
"""

from datetime import time

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from twiggy_shared.vocabulary import (
    PRICE_BAND_MAX,
    PRICE_BAND_MIN,
    SPICE_MAX,
    SPICE_MIN,
    Allergen,
    VegType,
)

from commerce_api.db.base import Base, sql_values


class Restaurant(Base):
    __tablename__ = "restaurants"
    __table_args__ = (
        CheckConstraint(f"price_band BETWEEN {PRICE_BAND_MIN} AND {PRICE_BAND_MAX}", name="price_band"),
        CheckConstraint("rating BETWEEN 0 AND 5", name="rating"),
        Index("ix_restaurants_city_cuisine", "city", "cuisine"),
    )

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    city: Mapped[str] = mapped_column(String(80))
    cuisine: Mapped[str] = mapped_column(String(80))
    # Untrusted text: some rows contain prompt injections. Never send it to a model.
    description: Mapped[str] = mapped_column(Text)
    lat: Mapped[float]
    lng: Mapped[float]
    rating: Mapped[float]
    opens_at: Mapped[time]
    # Earlier than opens_at when the restaurant closes after midnight.
    closes_at: Mapped[time]
    is_open: Mapped[bool]
    price_band: Mapped[int]

    dishes: Mapped[list["Dish"]] = relationship(back_populates="restaurant")


class Dish(Base):
    __tablename__ = "dishes"
    __table_args__ = (
        CheckConstraint(f"veg_type IN ({sql_values(VegType)})", name="veg_type"),
        CheckConstraint("NOT jain_friendly OR veg_type = 'veg'", name="jain_is_veg"),
        CheckConstraint(f"allergens <@ ARRAY[{sql_values(Allergen)}]::text[]", name="allergens_known"),
        CheckConstraint(f"spice_level BETWEEN {SPICE_MIN} AND {SPICE_MAX}", name="spice_level"),
        CheckConstraint("price > 0", name="price_positive"),
        CheckConstraint("prep_minutes > 0", name="prep_positive"),
        CheckConstraint("rating BETWEEN 0 AND 5", name="rating"),
    )

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    veg_type: Mapped[str] = mapped_column(String(10))
    jain_friendly: Mapped[bool]
    spice_level: Mapped[int]
    allergens: Mapped[list[str]] = mapped_column(ARRAY(Text))
    price: Mapped[int]  # whole rupees
    prep_minutes: Mapped[int]
    rating: Mapped[float]

    restaurant: Mapped[Restaurant] = relationship(back_populates="dishes")
