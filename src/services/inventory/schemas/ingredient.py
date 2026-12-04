"""
Ingredient Schema Module

This module defines the Pydantic schemas used to validate the ingredient data
sent to the inventory service (creation and partial update).

Author: Zacchary Bedard-Chenier
Date: 20/11/2026
Version: 1.0
"""


from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from ..models.enums import MesureUnit
from ..services import inventory_rules

# name of an ingredient: 1 to 100 characters, not only spaces (same rule for the creation and the update)
IngredientName = Annotated[str, Field(min_length=1, max_length=100), AfterValidator(inventory_rules.validate_not_blank)]


class IngredientDbSchema(BaseModel):
    name: IngredientName
    mesure_unit: MesureUnit
    reorder_threshold: int = Field(default=0, ge=0)
    # days the ingredient lasts after it is ordered, absent = never expires
    shelf_life_days: int | None = Field(default=None, ge=1)
    # one package sold by the supplier: its size (in the unit of the ingredient) and its price
    package_size: Decimal = Field(gt=0, decimal_places=3)
    package_price: Decimal = Field(gt=0, decimal_places=2)


# for updating an ingredient
# every field can be absent, only the fields that are sent will be changed
class IngredientUpdateDbSchema(BaseModel):
    name: IngredientName | None = None
    mesure_unit: MesureUnit | None = None
    reorder_threshold: int | None = Field(default=None, ge=0)
    shelf_life_days: int | None = Field(default=None, ge=1)  # null = never expires
    package_size: Decimal | None = Field(default=None, gt=0, decimal_places=3)
    package_price: Decimal | None = Field(default=None, gt=0, decimal_places=2)
