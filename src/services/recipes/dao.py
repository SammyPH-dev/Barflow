from sqlalchemy.orm import Session
from .models import RecipeIngredientModel, RecipeModel
from .schemas import RecipeCreate
from sqlalchemy import select
from sqlalchemy.orm import selectinload


def get_recipes(
    session: Session,
    ingredient_ids: list[int] | None = None,
    recipe_ids: list[int] | None = None,
) -> list[RecipeModel]:
    """Retrieve recipes, optionally filtering by ingredients and recipe IDs."""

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

    if recipe_ids is not None:
        statement = statement.where(
            RecipeModel.recipe_id.in_(recipe_ids)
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

def update_recipe(
    session: Session,
    recipe_id: int,
    recipe_data: RecipeCreate,
) -> RecipeModel | None:
    """Replace a recipe's details and ingredient list."""

    recipe = get_recipe_by_id(session, recipe_id)

    if recipe is None:
        return None

    try:
        # Update the recipe's main details.
        recipe.name = recipe_data.name
        recipe.description = recipe_data.description
        recipe.image_url = recipe_data.image_url
        recipe.base_price = recipe_data.base_price

        # Remove the old ingredient rows.
        recipe.ingredients.clear()

        # Execute those deletions before inserting replacement rows.
        # This avoids duplicate keys when reusing an ingredient ID.
        session.flush()

        # Attach the replacement ingredients.
        for ingredient in recipe_data.ingredient_ids:
            recipe.ingredients.append(
                RecipeIngredientModel(
                    ingredient_id=ingredient.ingredient_id,
                    quantity=ingredient.quantity,
                    unit=ingredient.unit,
                )
            )

        # Save the recipe and its replacement ingredients together.
        session.commit()
    except Exception:
        session.rollback()
        raise

    session.refresh(recipe)

    return recipe