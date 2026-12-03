"""Pydantic request and response models for discount endpoints."""

from datetime import datetime
from decimal import Decimal

from pydantic import ConfigDict, Field, field_validator
from pydantic import BaseModel

# Author: Jason
class DiscountBase(BaseModel):
    """Shared validated fields for creating a discount."""

    promo_code: str = Field(
        min_length=1,
        max_length=50
    )
    rate: Decimal = Field(
        gt=Decimal("0"),
        le=Decimal("1")
    )
    is_active: bool = True
    expired_at: datetime

    @field_validator("promo_code")
    @classmethod
    def normalize_promo_code(cls, value: str) -> str:
        """Trim a promo code and normalize it to uppercase."""
        value = value.strip().upper()
        if not value:
            raise ValueError("Promo code cannot be blank")
        return value
class DiscountCreate(DiscountBase):
    """Request body for creating a discount and assigning it to recipes."""

    recipe_ids: list[int] = Field(min_length=1)

    @field_validator("recipe_ids")
    @classmethod
    def validate_recipe_ids(cls, value: list[int]) -> list[int]:
        """Require distinct positive recipe IDs."""
        if any(recipe_id <= 0 for recipe_id in value):
            raise ValueError("Recipe IDs must be positive")
        if len(value) != len(set(value)):
            raise ValueError("Recipe IDs must be unique")
        return value

class DiscountUpdate(BaseModel):
    """Request body containing any discount fields to update."""
    promo_code: str | None = Field(min_length=1, max_length=50, default = None)
    rate: Decimal | None = Field(
        default=None,
        gt=Decimal("0"),
        le=Decimal("1")
    )
    is_active: bool | None = None
    expired_at: datetime | None = None
    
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


class DiscountResponse(BaseModel):
    """Serialized discount returned by the API."""
    id: int
    promo_code: str
    rate: Decimal
    is_active: bool
    created_at: datetime
    expired_at: datetime
    recipe_ids: list[int]

    model_config = ConfigDict(from_attributes=True)

#