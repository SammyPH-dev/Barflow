from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from . import service
from .dependencies import get_authorization
from .database_connection import get_session
from .schemas import RecipeCreate, RecipeResponse
from .models import RecipeModel

# Group the recipe endpoints under a shared URL prefix.
router = APIRouter(
    prefix="/api/v1/recipes",
)

def _to_recipe_response(recipe: RecipeModel) -> RecipeResponse:
    """Convert a database recipe into the format returned by the API."""

    return RecipeResponse(
        recipe_id=recipe.recipe_id,
        name=recipe.name,
        description=recipe.description,
        image_url=recipe.image_url,
        base_price=recipe.base_price,
        ingredient_ids=[
            {
                "ingredient_id": ingredient.ingredient_id,
                "quantity": ingredient.quantity,
                "unit": ingredient.unit,
            }
            for ingredient in recipe.ingredients
        ],
    )

@router.get("/health")
def health_check() -> dict[str, str]:
    """Confirm that the recipe service is running."""
    return {"status": "ok"}


"""
GET /api/v1/recipes

1. No filters:
   /api/v1/recipes
   Returns all recipes, including their ingredients.
   Use: displaying the recipe catalog.

2. Filter by ingredient IDs:
   /api/v1/recipes?ingredient_ids=11&ingredient_ids=23
   Returns recipes containing ingredient 11 OR 23.
   Each recipe appears once, with its complete ingredient list.
   Use: finding drinks that use ingredients approaching expiry.

3. Filter by recipe IDs:
   /api/v1/recipes?recipe_ids=1&recipe_ids=2
   Returns recipes 1 and 2, if they exist.
   Use: retrieving recipe details for popular drinks identified by sales.

4. Combine both filters:
   /api/v1/recipes?recipe_ids=1&recipe_ids=2&ingredient_ids=23
   Returns only recipes among IDs 1 and 2 that contain ingredient 23.
   Use: narrowing a selected group of recipes by ingredient.

Repeat a parameter to supply multiple IDs.
Results are ordered by recipe ID, not by the order of requested IDs.
Missing recipe IDs are omitted and no matches returns [] with HTTP 200.
These filters do not check stock availability or ingredient expiry.
"""
@router.get("", response_model=list[RecipeResponse])
def list_recipes(
    ingredient_ids: list[int] | None = Query(default=None),
    recipe_ids: list[int] | None = Query(default=None),
    session: Session = Depends(get_session),
) -> list[RecipeResponse]:
    """Return recipes, optionally filtered by ingredients and recipe IDs."""

    recipes = service.get_recipes(
        session,
        ingredient_ids=ingredient_ids,
        recipe_ids=recipe_ids,
    )

    return [
        _to_recipe_response(recipe)
        for recipe in recipes
    ]

@router.get("/{recipe_id}", response_model=RecipeResponse)
def read_recipe(
    recipe_id: int,
    session: Session = Depends(get_session),
) -> RecipeResponse:
    """Return one recipe, or respond with 404 if it does not exist."""

    recipe = service.get_recipe_by_id(session, recipe_id)

    # Stop here if the database found no matching recipe.
    if recipe is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recipe not found",
        )

    # Convert the saved recipe into the API response.
    return _to_recipe_response(recipe)

@router.post("", response_model=RecipeResponse, status_code=status.HTTP_201_CREATED)
def add_recipe(
    recipe_data: RecipeCreate,
    authorization: str = Depends(get_authorization),
    session: Session = Depends(get_session),
) -> RecipeResponse:
    """Validate and save a new recipe."""

    recipe = service.create_recipe(
        session,
        recipe_data,
        authorization=authorization,
    )

    return _to_recipe_response(recipe)

@router.put("/{recipe_id}", response_model=RecipeResponse)
def replace_recipe(
    recipe_id: int,
    recipe_data: RecipeCreate,
    authorization: str = Depends(get_authorization),
    session: Session = Depends(get_session),
) -> RecipeResponse:
    """Validate and replace an existing recipe."""

    recipe = service.update_recipe(
        session,
        recipe_id,
        recipe_data,
        authorization=authorization,
    )

    if recipe is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recipe not found",
        )

    return _to_recipe_response(recipe)


