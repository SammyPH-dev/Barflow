"""
Inventory Validation Rules Module

This module contains the custom validation rules used by the inventory schemas:
unique ingredients in a deduction or a return.

Author: Zacchary Bedard-Chenier
Date: 20/11/2026
Version: 1.0
"""


def validate_unique_ingredients(items):
    # Validates the list of ingredients of a deduction
    # Each ingredient can only be there once (quantities must be merged if multiple of the same ingredient appears)
    ingredient_ids = [item.ingredient_id for item in items]

    # If the list and its set version don't have the same length,
    # it means that one ingredient was there more than once
    if len(ingredient_ids) != len(set(ingredient_ids)):
        raise ValueError("Each ingredient can only appear once, merge the quantities.")
    return items
