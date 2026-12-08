from datetime import date
from decimal import Decimal
from typing import List, Optional, Literal
from enum import StrEnum

from pydantic import BaseModel, Field, ConfigDict


class StatusResponse(BaseModel):
    """Response from the service's root endpoint."""

    message: str


class Stock(BaseModel):
    """Usable inventory information for one ingredient."""

    ingredient_id: int
    name: str
    mesure_unit: str  # Keep the spelling used by the inventory API.
    usable_quantity: Decimal = Field(ge=0)
    reorder_threshold: Decimal = Field(ge=0)
    below_threshold: bool
    next_expiry: date | None


class RecipeIngredient(BaseModel):
    """One ingredient and the amount required for one serving."""

    ingredient_id: int
    quantity: Decimal = Field(gt=0)
    unit: str


class Recipe(BaseModel):
    """A recipe received from the recipe service."""

    recipe_id: int
    name: str
    description: str = ""
    ingredient_ids: list[RecipeIngredient]
    image_url: str | None = None
    base_price: Decimal = Field(ge=0)

class AvailableRecipe(Recipe):
    is_available: bool


class PopularDrink(BaseModel):
    """A drink recommended because of its sales."""

    recipe_id: int
    name: str
    quantity_ordered: int | None = Field(default=None, ge=0)
    image_url: str | None = None
    base_price: Decimal = Field(ge=0)


class ExpiringDrink(BaseModel):
    """A drink recommended because an ingredient approaches expiry."""

    recipe_id: int
    name: str
    reason: str
    image_url: str | None = None
    base_price: Decimal = Field(ge=0)


class Recommendations(BaseModel):
    """The two recommendation lists returned together."""

    expiring_drinks: list[ExpiringDrink]
    popular_drinks: list[PopularDrink]

class RecipeSalesCount(BaseModel):
    """Number of servings sold for one recipe"""

    recipe_id: int
    quantity_ordered: int = Field(ge=0)

"""
    The following classes below are
    straight copy paste from Jason's schemas.
    In order to validate the ouput of the order's endpoints from the recommendation side via pydantic.
"""

class OrderItemBase(BaseModel):
    """Shared fields and validation for an order line item."""

    recipes_id: int = Field(..., gt=0, description="ID of the cocktail/drink recipe")
    quantity: int = Field(default=1, ge=1, le=50, description="Number of units ordered")
    special_instructions: Optional[str] = Field(default=None, max_length=255, examples=["No ice", "Extra lime"])

class OrderItemResponse(OrderItemBase):
    """Serialized order item, including its stored prices and identifiers."""
    id:int
    order_id: int
    unit_price: Decimal
    line_total: Decimal
    model_config = ConfigDict(from_attributes=True)

class OrderResponse(BaseModel):
    """Orders returned together."""
    id: int
    table_number: Optional[str]
    bartender_id: Optional[int]
    discount_id: Optional[int]
    status: OrderStatus

    subtotal: Decimal
    discount_amount: Decimal
    tax_gst: Decimal
    tax_qst: Decimal
    tip_amount: Decimal
    total_amount: Decimal

    notes: Optional[str]
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemResponse] = Field(default_factory=list)
    model_config = ConfigDict(from_attributes=True)

class OrderResponse(BaseModel):
    """Order fields needed to calculate popularity."""

    status: Literal["OPEN", "IN_PROGRESS", "COMPLETED", "CANCELLED"]
    items: list[OrderItemResponse]