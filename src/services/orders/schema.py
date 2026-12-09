"""Pydantic request and response models for the orders API."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from .model import OrderStatus

# defines how data enters and leaves your HTTP endpoints via JSON.

#change to push
# === Orderitem Schemas ===

class OrderItemBase(BaseModel):
    """Shared fields and validation for an order line item."""

    recipes_id: int = Field(..., gt=0, description="ID of the cocktail/drink recipe")
    quantity: int = Field(default=1, ge=1, le=50, description="Number of units ordered")
    special_instructions: Optional[str] = Field(default=None, max_length=255, examples=["No ice", "Extra lime"])

class OrderItemCreate(OrderItemBase):
    """Request body for adding one recipe item to an order."""
    pass

class OrderitemUpdate(BaseModel):
    """Request body for changing an order item's quantity or instructions."""
    quantity: Optional[int] = Field(default=None, ge=1, le=50)
    special_instructions: Optional[str] = Field(default=None, max_length=255)

class OrderItemResponse(OrderItemBase):
    """Serialized order item, including its stored prices and identifiers."""
    id:int
    order_id: int
    unit_price: Decimal
    line_total: Decimal
    model_config = ConfigDict(from_attributes=True)

class RecipePriceResponse(BaseModel):
    """Price fields read from the recipe service."""

    recipe_id: int = Field(gt=0)
    base_price: Decimal = Field(ge=Decimal("0"))

# Order Schemas

class OrderCreate(BaseModel):
    """Request body for creating an order with optional initial items."""
    table_number: Optional[str] = Field(default=None, max_length=20, examples=["T-04", "BAR-2"])
    promo_code: Optional[str] = Field(default=None, max_length=50, description="Optional promo code to evaluate")
    notes: Optional[str] = Field(default=None, max_length=255)
    items: List[OrderItemCreate] = Field(default_factory=list, description="Initial drinks added to the order")

class OrderStatusUpdate(BaseModel):
    """Request body for changing an order's status and optional tip."""
    status: OrderStatus
    tip_amount: Optional[Decimal] = Field(default=None, ge=Decimal("0.00"))

class ApplyDiscountRequest(BaseModel):
    """Promo code supplied when applying a discount to an order."""
    promo_code: str = Field(..., min_length=1, max_length=50)

class OrderResponse(BaseModel):
    """Serialized order including totals, status, timestamps, and items."""
    id:int
    table_number: Optional[str]
    bartender_id:Optional[int]
    discount_id: Optional[int]
    status: OrderStatus

    subtotal:Decimal
    discount_amount:Decimal
    tax_gst:Decimal
    tax_qst:Decimal
    tip_amount:Decimal
    total_amount:Decimal

    notes:Optional[str]
    created_at:datetime
    updated_at:datetime
    items:List[OrderItemResponse] = Field(default_factory=list)
    model_config=ConfigDict(from_attributes=True)
class DiscountType(StrEnum):
    """Discount types returned by the discount service."""

    PERCENTAGE = "percentage"
    FIXED_AMOUNT = "fixed_amount"


class DiscountValidationResponse(BaseModel):
    """Validated discount details and eligible recipe IDs."""

    id: int
    discount_type: DiscountType
    amount: Decimal
    eligible_recipe_ids: list[int]

