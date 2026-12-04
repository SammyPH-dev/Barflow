"""Pydantic request and response models for discount endpoints."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, ConfigDict, Field, StringConstraints
from pydantic import BaseModel

<<<<<<< Updated upstream

=======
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
    if len(value) != len(set(value)):
        raise ValueError("Recipe IDs must be unique")
    return value

RecipeIds = Annotated[
    list[Annotated[int, Field(gt=0)]],
    Field(min_length=1),
    AfterValidator(validate_unique_recipe_ids),
]
>>>>>>> Stashed changes
class DiscountBase(BaseModel):
    """Shared validated fields for creating a discount."""

    promo_code: PromoCode = Field(
        min_length=1,
        max_length=50
    )
    rate: Decimal = Field(
        gt=Decimal("0"),
        le=Decimal("1")
    )
    is_active: bool = True
<<<<<<< Updated upstream

    @field_validator("promo_code")
    @classmethod
    def normalize_promo_code(cls, value: str) -> str:
        """Trim a promo code and normalize it to uppercase."""
        value = value.strip().upper()
        if not value:
            raise ValueError("Promo code cannot be blank")
        return value
class DiscountCreate(DiscountBase):
    """Request body for creating a discount."""
    pass

=======
    expired_at: datetime
class DiscountCreate(DiscountBase):
    """Request body for creating a discount and assigning it to recipes."""

    recipe_ids: RecipeIds = Field(min_length=1)
>>>>>>> Stashed changes
class DiscountUpdate(BaseModel):
    """Request body containing any discount fields to update."""
    promo_code: PromoCode | None = Field(min_length=1, max_length=50, default = None)
    rate: Decimal | None = Field(
        default=None,
        gt=Decimal("0"),
        le=Decimal("1")
    )
    is_active: bool | None = None
<<<<<<< Updated upstream
    
    @field_validator("promo_code")
    @classmethod
    def normalize_promo_code(cls, value: str | None) -> str | None:
        """Normalize a supplied promo code, preserving ``None`` for omitted data."""
        if value is None:
            return None
        
        value = value.strip().upper()
        if not value:
            raise ValueError("Promo code cannot be blank")
        return value


=======
    expired_at: datetime | None = None
>>>>>>> Stashed changes
class DiscountResponse(BaseModel):
    """Serialized discount returned by the API."""
    id: int
    promo_code: str
    rate: Decimal
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class DiscountValidateRequest(BaseModel):
    promo_code:PromoCode = Field(min_length=1, max_length=50)
    recipe_ids: RecipeIds = Field(min_length=1)
class DiscountValidateResponse(BaseModel):
    id: int
    rate: Decimal
    eligible_recipe_ids: list[int]