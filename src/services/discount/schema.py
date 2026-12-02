from datetime import datetime
from decimal import Decimal

from pydantic import ConfigDict, Field, field_validator
from pydantic import BaseModel


class DiscountBase(BaseModel):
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
        value = value.strip().upper()
        if not value:
            raise ValueError("Promo code cannot be blank")
        return value
class DiscountCreate(DiscountBase):
    pass

class DiscountUpdate(BaseModel):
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
        if value is None:
            return None
        
        value = value.strip().upper()
        if not value:
            raise ValueError("Promo code cannot be blank")
        return value


class DiscountResponse(BaseModel):
    id: int
    promo_code: str
    rate: Decimal
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

#