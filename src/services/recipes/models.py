from sqlalchemy import Column, Integer, Numeric, String, Text, ForeignKey
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Base class for the recipe service's database models."""

    pass

class RecipeModel(Base):
    """Store a recipe's details and price before discounts."""

    __tablename__ = "recipes"

    recipe_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=False, default="")
    image_url = Column(Text, nullable=True)
    base_price = Column(Numeric(10, 2), nullable=False)

    # Load the ingredient rows belonging to this recipe.
    ingredients = relationship(
        "RecipeIngredientModel",
        back_populates="recipe",
        cascade="all, delete-orphan", #Deleting all the ingredients rows that are part of a deleted recipe
    )

class RecipeIngredientModel(Base):
    """Store the amount of one ingredient needed for one recipe."""

    __tablename__ = "recipe_ingredients"

    recipe_id = Column(
        Integer,
        ForeignKey("recipes.recipe_id"),
        primary_key=True,
    )
    ingredient_id = Column(Integer, primary_key=True)
    quantity = Column(Numeric(12, 3), nullable=False)
    unit = Column(String(20), nullable=False)

    # Access the recipe that owns this ingredient row.
    recipe = relationship(
        "RecipeModel",
        back_populates="ingredients",
    )

