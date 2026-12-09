"""
Ingredient Service Module

This module contains the business logic of the ingredients:
listing the ingredients and loading the ones used by an order.

Author: Zacchary Bedard-Chenier
Date: 20/11/2026
Version: 1.0
"""

from sqlalchemy import select

from ..models import Ingredient
from .errors import NotFoundError


def get_all_ingredients(session):
    # Return every ingredient, sorted by name
    return list(session.scalars(select(Ingredient).order_by(Ingredient._name)))


def load_ingredients(session, ingredient_ids):
    """Loads the ingredients with these ids as {id: Ingredient}.

    Used by the client orders (deductions and returns) and the supplier orders.

    Raises:
        NotFoundError: If one of the ids is not an existing ingredient.
    """
    wanted_ids = set(ingredient_ids)

    query = select(Ingredient).where(Ingredient._id.in_(wanted_ids))
    ingredients = {ingredient._id: ingredient for ingredient in session.scalars(query)}

    missing = wanted_ids - set(ingredients)
    if missing:
        raise NotFoundError(f'Unknown ingredient(s): {sorted(missing)}.')

    return ingredients

