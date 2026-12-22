"""Request and response bodies."""

from typing import Annotated, Self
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
from twiggy_shared.vocabulary import Allergen, Diet

from commerce_api.domain.normalise import normalise_city, normalise_diet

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
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class ProfileInput(BaseModel):
    diet: DietInput
    allergens: AllergensInput = []
    city: CityInput | None = None
    budget: BudgetInput | None = None


class ProfileUpdate(BaseModel):
    """Only the fields sent are changed. Send null to clear budget or city."""

    diet: DietInput | None = None
    allergens: AllergensInput | None = None
    city: CityInput | None = None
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
    budget: int | None


class MeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str | None
    profile: ProfileResponse
