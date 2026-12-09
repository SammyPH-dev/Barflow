"""Default recipes inserted when the recipe table is empty."""
from decimal import Decimal
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from .models import RecipeModel, RecipeIngredientModel


def default_recipes_if_db_empty(session: Session) -> None:
    """Leave existing recipes untouched; populate only an empty table."""

    recipe_count = session.execute(
        select(func.count()).select_from(RecipeModel)
    ).scalar_one()

    if recipe_count > 0:
        return

    # Starting recipes and the ingredients required for one serving.
    # Ingredient IDs must match the inventory database.
    recipes_data = [
        {
            "name": "Margarita",
            "description": "Tequila, triple sec and lime juice.",
            "image_url": "margarita.png",
            "base_price": "14.00",
            "ingredients": [
                (5, "50.000", "ml"),
                (6, "25.000", "ml"),
                (11, "25.000", "ml"),
            ],
        },
        {
            "name": "Mojito",
            "description": "Rum, lime juice, mint, simple syrup and soda water.",
            "image_url": "Mojito.svg",
            "base_price": "14.00",
            "ingredients": [
                (1, "50.000", "ml"),
                (11, "25.000", "ml"),
                (23, "5.000", "g"),
                (10, "15.000", "ml"),
                (16, "100.000", "ml"),
            ],
        },
        {
            "name": "Gin and Tonic",
            "description": "Gin, tonic water and a splash of lime juice.",
            "image_url": "Gin_tonic.svg",
            "base_price": "12.00",
            "ingredients": [
                (3, "50.000", "ml"),
                (17, "150.000", "ml"),
                (11, "10.000", "ml"),
            ],
        },
        {
            "name": "Vodka Cranberry",
            "description": "Vodka, cranberry juice and lime juice.",
            "image_url": "vodka_cranberry.svg",
            "base_price": "12.00",
            "ingredients": [
                (2, "50.000", "ml"),
                (13, "120.000", "ml"),
                (11, "15.000", "ml"),
            ],
        },
        {
            "name": "Maple Cream Martini",
            "description": "Vodka, cream and maple syrup. A coffee-free alternative to an Espresso Martini.",
            "image_url": "espresso_martini.png",
            "base_price": "16.00",
            "ingredients": [
                (2, "45.000", "ml"),
                (15, "30.000", "ml"),
                (9, "15.000", "ml"),
            ],
        },
        {
            "name": "House Ginger Cooler",
            "description": "Ginger beer and lime juice. A refreshing alternative to house lager.",
            "image_url": "lager_maison.png",
            "base_price": "8.00",
            "ingredients": [
                (18, "300.000", "ml"),
                (11, "15.000", "ml"),
            ],
        },
        {
            "name": "Cherry Gin Aperitif",
            "description": "Gin, vermouth and cherry syrup. A sweeter Negroni-inspired variation without Campari.",
            "image_url": "negroni.png",
            "base_price": "15.00",
            "ingredients": [
                (3, "30.000", "ml"),
                (7, "30.000", "ml"),
                (8, "10.000", "ml"),
            ],
        },
        {
            "name": "Maple Whisky",
            "description": "Whisky sweetened with maple syrup. An Old Fashioned-inspired variation without bitters.",
            "image_url": "old_fashion.png",
            "base_price": "15.00",
            "ingredients": [
                (4, "60.000", "ml"),
                (9, "10.000", "ml"),
            ],
        },
        {
            "name": "Tequila Citrus Fizz",
            "description": "Tequila, triple sec, lime juice and soda water. A grapefruit-free Paloma-inspired variation.",
            "image_url": "paloma.png",
            "base_price": "13.00",
            "ingredients": [
                (5, "50.000", "ml"),
                (6, "15.000", "ml"),
                (11, "25.000", "ml"),
                (16, "100.000", "ml"),
            ],
        },
    ]

    for data in recipes_data:
        # Create the parent recipe object.
        recipe = RecipeModel(
            name=data["name"],
            description=data["description"],
            image_url=data["image_url"],
            base_price=Decimal(data["base_price"]),
        )

        # Create and attach each ingredient requirement.
        for ingredient_id, quantity, unit in data["ingredients"]:
            recipe.ingredients.append(
                RecipeIngredientModel(
                    ingredient_id=ingredient_id,
                    quantity=Decimal(quantity),
                    unit=unit,
                )
            )

        # Stage the recipe and its attached ingredients for saving.
        session.add(recipe)