from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from .dao import create_recipe, get_recipe_by_id, get_recipes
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

@router.get("", response_model=list[RecipeResponse])
def list_recipes(
    ingredient_ids: list[int] | None = Query(default=None),
    session: Session = Depends(get_session),
) -> list[RecipeResponse]:
    """Return all recipes, or recipes containing any requested ingredient."""

    recipes = get_recipes(
        session,
        ingredient_ids=ingredient_ids,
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

    recipe = get_recipe_by_id(session, recipe_id)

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
    session: Session = Depends(get_session),
) -> RecipeResponse:
    """Create a recipe and return its saved details."""

    # Save the validated request using our database function.
    recipe = create_recipe(session, recipe_data)

    # Using helper function to convert the database object into the API response.
    return _to_recipe_response(recipe)
