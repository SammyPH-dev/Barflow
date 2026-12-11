"""Recipe price lookups through the gateway."""

import os
from decimal import Decimal, InvalidOperation
from typing import Optional

import httpx
from fastapi import HTTPException, status
from pydantic import ValidationError

from .schema import RecipePriceResponse


def lookup_recipe_prices(
    recipe_ids: list[int],
    authorization: str,
) -> dict[int, Decimal]:
    """Fetch prices for multiple recipes in one request through the gateway.

    Duplicate recipe IDs are removed before the request.

    Args:
        recipe_ids: Recipe IDs whose current prices are needed.
        authorization: Authorization header forwarded to the gateway.

    Returns:
        A mapping from recipe ID to its base price; an empty input returns an
        empty mapping.

    Raises:
        HTTPException: If the gateway is unavailable, rejects the request, or
            returns invalid recipe data.
    """
    recipe_ids = list(dict.fromkeys(recipe_ids))
    if not recipe_ids:
        return {}

    gateway_url = os.getenv("GATEWAY_URL")
    if not gateway_url:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Recipe service unavailable",
        )

    try:
        response = httpx.get(
            f"{gateway_url}/api/v1/recipes",
            params=[("recipe_ids", recipe_id) for recipe_id in recipe_ids],
            headers={"Authorization": authorization},
            timeout=10,
        )
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Recipe service unavailable",
        ) from error

    if response.status_code in (401, 403):
        raise HTTPException(response.status_code, detail="Recipe access denied")
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail="Unable to fetch recipe")

    try:
        recipes = response.json()
        if not isinstance(recipes, list):
            raise ValueError("Expected a recipe list")

        parsed_recipes = [
            RecipePriceResponse.model_validate(recipe)
            for recipe in recipes
        ]
        return {
            recipe.recipe_id: recipe.base_price
            for recipe in parsed_recipes
        }
    except (ValueError, TypeError, ValidationError, InvalidOperation) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Recipe service returned an invalid response",
        ) from error


def lookup_recipe_price(recipe_id: int, authorization: str) -> Optional[Decimal]:
    """Fetch one recipe price using the bulk recipe endpoint.

    Args:
        recipe_id: Recipe ID whose current price is needed.
        authorization: Authorization header forwarded to the gateway.

    Returns:
        The recipe's base price, or ``None`` if the recipe is not returned.

    Raises:
        HTTPException: If the gateway is unavailable, rejects the request, or
            returns invalid recipe data.
    """
    return lookup_recipe_prices([recipe_id], authorization).get(recipe_id)
