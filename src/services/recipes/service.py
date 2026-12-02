from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from . import dao
from .models import RecipeModel
from .schemas import InventoryIngredient, RecipeCreate
import os
import httpx
from .inventory_client import get_inventory_ingredients

def validate_recipe_ingredients(
    recipe_data: RecipeCreate,
    inventory_ingredients: list[InventoryIngredient],
) -> None:
    """Check that every ingredient exists and uses the inventory's unit."""

    # Index inventory ingredients by ID for quick lookups.
    ingredients_by_id = {
        ingredient.id: ingredient
        for ingredient in inventory_ingredients
    }

    for ingredient in recipe_data.ingredient_ids:
        inventory_ingredient = ingredients_by_id.get(
            ingredient.ingredient_id
        )

        # Reject ingredient IDs that inventory does not recognize.
        if inventory_ingredient is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Ingredient {ingredient.ingredient_id} does not exist.",
            )

        # Require the same measurement unit as inventory.
        if ingredient.unit != inventory_ingredient.mesure_unit:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"Ingredient {ingredient.ingredient_id} must use "
                    f"'{inventory_ingredient.mesure_unit}' as its unit."
                ),
            )


def get_recipes(
    session: Session,
    ingredient_ids: list[int] | None = None,
    recipe_ids: list[int] | None = None,
) -> list[RecipeModel]:
    """Retrieve recipes using the optional ingredient and recipe ID filters."""

    return dao.get_recipes(
        session,
        ingredient_ids=ingredient_ids,
        recipe_ids=recipe_ids,
    )


def get_recipe_by_id(
    session: Session,
    recipe_id: int,
) -> RecipeModel | None:
    """Retrieve one recipe, or None when it does not exist."""

    return dao.get_recipe_by_id(session, recipe_id)


def create_recipe(
    session: Session,
    recipe_data: RecipeCreate,
    authorization: str,
) -> RecipeModel:
    """Validate the ingredients before saving a new recipe."""

    _validate_with_inventory(recipe_data, authorization)

    # Save only if inventory validation succeeds.
    return dao.create_recipe(session, recipe_data)


def update_recipe(
    session: Session,
    recipe_id: int,
    recipe_data: RecipeCreate,
    authorization: str,
) -> RecipeModel | None:
    """Validate the ingredients before replacing an existing recipe."""

    # Avoid contacting inventory when the recipe does not exist.
    if dao.get_recipe_by_id(session, recipe_id) is None:
        return None

    _validate_with_inventory(recipe_data, authorization)

    return dao.update_recipe(session, recipe_id, recipe_data)


def _validate_with_inventory(
    recipe_data: RecipeCreate,
    authorization: str,
) -> None:
    """Fetch inventory through the gateway, then validate the recipe."""

    gateway_url = os.getenv(
        "GATEWAY_URL",
        "http://localhost:8000",
    )

    try:
        ingredients = get_inventory_ingredients(
            gateway_url=gateway_url,
            authorization=authorization,
        )
    except httpx.TimeoutException as error:
        raise HTTPException(
            status_code=504,
            detail="Inventory validation timed out.",
        ) from error
    except httpx.HTTPStatusError as error:
        upstream_status = error.response.status_code

        # Preserve authentication failures
        if upstream_status in (401, 403):
            raise HTTPException(
                status_code=upstream_status,
                detail="Inventory access was denied.",
                headers=(
                    {"WWW-Authenticate": "Bearer"}
                    if upstream_status == 401
                    else None
                ),
            ) from error

        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve inventory ingredients.",
        ) from error
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=503,
            detail="The inventory gateway could not be reached.",
        ) from error
    except (ValueError, KeyError, TypeError) as error:
        raise HTTPException(
            status_code=502,
            detail="Inventory returned an invalid response.",
        ) from error

    validate_recipe_ingredients(recipe_data, ingredients)
