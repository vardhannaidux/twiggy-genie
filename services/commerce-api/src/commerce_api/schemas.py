"""Request and response bodies."""

from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
    model_validator,
)
from twiggy_shared.normalise import normalise_city, normalise_diet
from twiggy_shared.vocabulary import SPICE_MAX, SPICE_MIN, Allergen, Diet

DietInput = Annotated[
    str, AfterValidator(normalise_diet), Field(description="veg, eggetarian, jain or nonveg")
]
AllergenName = Annotated[str, StringConstraints(max_length=50)]
AllergensInput = Annotated[
    list[AllergenName],
    Field(max_length=30, description="Common names work, such as peanuts or milk", examples=[["peanuts"]]),
]
BudgetInput = Annotated[int, Field(gt=0, le=1_000_000, description="Rupees per order")]
CityInput = Annotated[str, StringConstraints(max_length=80), AfterValidator(normalise_city)]
AddressInput = Annotated[
    str,
    StringConstraints(max_length=160),
    # One line, so it cannot break the layout of an order summary.
    AfterValidator(lambda text: " ".join(text.split()) or None),
    Field(description="House, street and area. The city is separate"),
]
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class ProfileInput(BaseModel):
    diet: DietInput
    allergens: AllergensInput = []
    city: CityInput | None = None
    address: AddressInput | None = None
    budget: BudgetInput | None = None


class ProfileUpdate(BaseModel):
    """Only the fields sent are changed. Send null to clear budget, city or address."""

    diet: DietInput | None = None
    allergens: AllergensInput | None = None
    city: CityInput | None = None
    address: AddressInput | None = None
    budget: BudgetInput | None = None

    @model_validator(mode="after")
    def safety_fields_cannot_be_null(self) -> Self:
        for name in ("diet", "allergens"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self


class SignupRequest(ProfileInput):
    email: Email
    password: Annotated[SecretStr, Field(min_length=8, max_length=128)]


class LoginRequest(BaseModel):
    email: Email
    password: Annotated[SecretStr, Field(max_length=128)]


class TokenResponse(BaseModel):
    token: str


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    diet: Diet
    allergens: list[Allergen]
    unverified_allergens: list[str] = Field(description="Not recorded in our data, so no dish can be added")
    city: str | None
    address: str | None
    budget: int | None


class MeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str | None
    profile: ProfileResponse


Spice = Annotated[int, Field(ge=SPICE_MIN, le=SPICE_MAX)]
Query = Annotated[str, StringConstraints(max_length=100, strip_whitespace=True)]


class MenuFilters(BaseModel):
    # A misspelt filter must fail. Ignoring it would return dishes the user ruled out.
    model_config = ConfigDict(extra="forbid")

    query: Query | None = None
    max_price: Annotated[int, Field(gt=0)] | None = None
    min_spice: Spice | None = None
    max_spice: Spice | None = None
    safe_only: bool = False


class SearchFilters(MenuFilters):
    safe_only: Literal[True] = Field(default=True, description="Search always hides unsafe dishes")
    cuisine: Query | None = None
    city: CityInput | None = None
    max_eta_minutes: Annotated[int, Field(gt=0)] | None = None
    min_rating: Annotated[float, Field(ge=0, le=5)] | None = None
    open_only: bool = True
    diet: DietInput | None = Field(default=None, description="Narrows the profile, never loosens it")
    exclude_allergens: AllergensInput = []
    limit: Annotated[int, Field(ge=1, le=25)] = 10


class CartItemRequest(BaseModel):
    dish_id: Annotated[str, StringConstraints(max_length=16)]
    quantity: Annotated[int, Field(ge=0, le=50)] = 1
    mode: Literal["add", "set"] = Field(
        default="add", description="set makes quantity the new amount; set with 0 removes the dish"
    )
    replace_cart: bool = Field(default=False, description="Empty a cart from another restaurant first")

    @model_validator(mode="after")
    def adding_needs_a_quantity(self) -> Self:
        if self.mode == "add" and self.quantity == 0:
            raise ValueError("quantity must be at least 1, or use mode set to remove a dish")
        return self


class PlaceOrderRequest(BaseModel):
    confirmation_id: Annotated[str, StringConstraints(max_length=200)]
