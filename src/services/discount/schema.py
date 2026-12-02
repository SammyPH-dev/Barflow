"""Pydantic request and response models for discount endpoints."""

from datetime import datetime
from decimal import Decimal

from pydantic import ConfigDict, Field, field_validator
from pydantic import BaseModel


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

class DiscountUpdate(BaseModel):
    """Request body containing any discount fields to update."""
    promo_code: str | None = Field(min_length=1, max_length=50, default = None)
    rate: Decimal | None = Field(
        default=None,
        gt=Decimal("0"),
        le=Decimal("1")
    )
    is_active: bool | None = None
    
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

    model_config = ConfigDict(from_attributes=True)

#