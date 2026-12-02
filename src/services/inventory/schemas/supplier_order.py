"""
Supplier Order Schema Module

This module defines the Pydantic schemas used to validate the supplier orders

Author: Zacchary Bedard-Chenier
Date: 20/11/2026
Version: 1.0
"""

from pydantic import BaseModel, Field


# one line of a supplier order = one ingredient, which becomes one lot in the inventory
# only the number of packages is sent: the quantity and the price come from the ingredient
# (package_size and package_price), so the client can never choose the price.
# The expiry date of the lot is not sent either, it is calculated from the shelf life of the ingredient
class SupplierOrderLineDbSchema(BaseModel):
    ingredient_id: int
    packages: int = Field(gt=0)


# an order can have as many lines (ingredients) as needed, but at least one
class SupplierOrderDbSchema(BaseModel):
    lines: list[SupplierOrderLineDbSchema] = Field(min_length=1)
