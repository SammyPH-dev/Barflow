"""Pydantic contracts for discount API requests and responses."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from .model import DiscountType


# Author: Jason

PromoCode = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_upper=True,
        min_length=1,
        max_length=50,
    ),
]

def validate_unique_recipe_ids(value: list[int]) -> list[int]:
    """Reject duplicate recipe IDs and return a valid list unchanged."""
    if len(value) != len(set(value)):
        raise ValueError("Recipe IDs must be unique")
    return value

RecipeIds = Annotated[
    list[Annotated[int, Field(gt=0)]],
    Field(min_length=1),
    AfterValidator(validate_unique_recipe_ids),
]

class DiscountBase(BaseModel):
    """Shared validated fields for creating a discount."""

    promo_code: PromoCode = Field(
        min_length=1,
        max_length=50
    )
    discount_type: DiscountType
    amount: Decimal = Field(
        gt=Decimal("0"),
        max_digits=10,
        decimal_places=2,
    )
    is_active: bool = True
    expired_at: datetime

    @model_validator(mode="after")
    def validate_percentage_amount(self) -> "DiscountBase":
        """Reject percentage discounts greater than 100."""
        if (
            self.discount_type == DiscountType.PERCENTAGE
            and self.amount > Decimal("100")
        ):
            raise ValueError("Percentage discounts cannot exceed 100")
        return self


class DiscountCreate(DiscountBase):
    """Request body for creating an expiring discount for selected recipes."""

    recipe_ids: RecipeIds = Field(min_length=1)

class DiscountUpdate(BaseModel):
    """Request body containing any discount fields to update."""
    promo_code: PromoCode | None = Field(min_length=1, max_length=50, default=None)
    discount_type: DiscountType | None = None
    amount: Decimal | None = Field(
        default=None,
        gt=Decimal("0"),
        max_digits=10,
        decimal_places=2,
    )
    is_active: bool | None = None
    expired_at: datetime | None = None

    @model_validator(mode="after")
    def validate_percentage_amount(self) -> "DiscountUpdate":
        """Reject explicitly supplied percentage discounts greater than 100."""
        if (
            self.discount_type == DiscountType.PERCENTAGE
            and self.amount is not None
            and self.amount > Decimal("100")
        ):
            raise ValueError("Percentage discounts cannot exceed 100")
        return self


class DiscountResponse(BaseModel):
    """Serialized discount returned by the API."""
    id: int
    promo_code: str
    discount_type: DiscountType
    amount: Decimal
    is_active: bool
    created_at: datetime
    expired_at: datetime
    recipe_ids: list[int]

    model_config = ConfigDict(from_attributes=True)

class DiscountValidateRequest(BaseModel):
    """Request body for checking a promo code against recipe IDs."""

    promo_code:PromoCode = Field(min_length=1, max_length=50)
    recipe_ids: RecipeIds = Field(min_length=1)


class DiscountValidateResponse(BaseModel):
    """Validated discount details and the eligible requested recipe IDs."""

    id: int
    discount_type: DiscountType
    amount: Decimal
    eligible_recipe_ids: list[int]


class DiscountBestItem(BaseModel):
    """Priced order line used to compare eligible discounts."""

    recipe_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=50)
    line_total: Decimal = Field(ge=Decimal("0"))


class DiscountBestRequest(BaseModel):
    """Order lines used to find the discount with the greatest savings."""

    items: list[DiscountBestItem] = Field(min_length=1)