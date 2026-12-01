from sqlalchemy.orm import Session
from .models import RecipeIngredientModel, RecipeModel
from .schemas import RecipeCreate
from sqlalchemy import select
from sqlalchemy.orm import selectinload


def get_recipes(
    session: Session,
    ingredient_ids: list[int] | None = None,
) -> list[RecipeModel]:
    """Retrieve recipes, optionally matching any supplied ingredient ID."""

    statement = (
        select(RecipeModel)
        .options(selectinload(RecipeModel.ingredients))
        .order_by(RecipeModel.recipe_id)
    )

    if ingredient_ids is not None:
        statement = statement.where(
            RecipeModel.ingredients.any(
                RecipeIngredientModel.ingredient_id.in_(ingredient_ids)
            )
        )

    return list(session.scalars(statement).all())

def get_recipe_by_id(
    session: Session,
    recipe_id: int,
) -> RecipeModel | None:
    """Retrieve one recipe and its ingredients, or None if not found."""

    statement = (
        select(RecipeModel)
        .where(RecipeModel.recipe_id == recipe_id)
        .options(selectinload(RecipeModel.ingredients))
    )

    return session.scalars(statement).one_or_none()

def create_recipe(
    session: Session,
    recipe_data: RecipeCreate,
) -> RecipeModel:
    """Save a recipe and its ingredient rows together."""

    # Build the recipe's database object.
    recipe = RecipeModel(
        name=recipe_data.name,
        description=recipe_data.description,
        image_url=recipe_data.image_url,
        base_price=recipe_data.base_price,
    )

    # Attach each ingredient row to the recipe.
    for ingredient in recipe_data.ingredient_ids:
        recipe.ingredients.append(
            RecipeIngredientModel(
                ingredient_id=ingredient.ingredient_id,
                quantity=ingredient.quantity,
                unit=ingredient.unit,
            )
        )

    try:
        # Stage the recipe and its related ingredients for insertion.
        session.add(recipe)

        # Save all rows in one transaction.
        session.commit()
    except Exception:
        # Reset the session if saving fails, then pass the error upwards.
        session.rollback()
        raise

    # Reload the saved recipe, including its generated ID.
    session.refresh(recipe)

    return recipe