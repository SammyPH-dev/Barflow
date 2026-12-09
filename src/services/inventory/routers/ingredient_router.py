"""
Ingredient Routes Module

This module implements the REST endpoint that lists the ingredients (name, unit, shelf life, reorder threshold).
Any logged-in user can read them.

Author: Zacchary Bedard-Chenier
Date: 20/11/2026
Version: 1.0
"""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from ..database_connection import get_session
from ..permissions import user_required
from ..services import ingredient_service
from .router_utils import money_json, quantity_json

router = APIRouter(tags=['ingredients'])


def ingredient_json(ingredient):
    return {
        'id': ingredient._id,
        'name': ingredient._name,
        'mesure_unit': ingredient._mesure_unit.value,
        'reorder_threshold': ingredient._reorder_threshold,
        'shelf_life_days': ingredient._shelf_life_days, # null = never expires
        'package_size': quantity_json(ingredient._package_size),
        'package_price': money_json(ingredient._package_price)
    }


# get_all_ingredients()
@router.get('/ingredients')
def get_all_ingredients(session: Session = Depends(get_session),
                        user: dict = Depends(user_required)):
    """Retrieve every ingredient, sorted by name.

    Returns:
        A JSON object containing a list of ingredients (id, name, mesure_unit,
        reorder_threshold, shelf_life_days, package_size, package_price) and HTTP 200 (OK).
        On error: HTTP 401 (Unauthorized) if the user headers are missing or invalid.
    """
    ingredients = ingredient_service.get_all_ingredients(session)

    return JSONResponse(
        {'ingredients': [ingredient_json(ingredient) for ingredient in ingredients]},
        status_code=200
    )

