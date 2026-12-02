from decimal import Decimal

from pydantic import BaseModel, Field, model_validator, field_validator


class RecipeIngredient(BaseModel):
    """An ingredient and the quantity needed for one serving."""

    ingredient_id: int = Field(gt=0)
    quantity: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=3,
    )
    unit: str = Field(min_length=1, max_length=20)

    @field_validator("unit", mode="before")
    @classmethod
    def strip_unit(cls, value):
        """Remove surrounding whitespace before validating the unit."""

        if isinstance(value, str):
            return value.strip()

        return value

class RecipeCreate(BaseModel):
    """Data required to create a drink recipe."""

    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="")
    image_url: str | None = None
    base_price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    ingredient_ids: list[RecipeIngredient] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_unique_ingredients(self):
        """Reject recipes containing the same ingredient more than once."""

        ingredient_ids = [
            ingredient.ingredient_id
            for ingredient in self.ingredient_ids
        ]

        if len(ingredient_ids) != len(set(ingredient_ids)):
            raise ValueError(
                "Each ingredient can appear only once in a recipe."
            )

        return self

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value):
        """Remove surrounding whitespace before validating the name."""

        if isinstance(value, str):
            return value.strip()

        return value

class RecipeResponse(RecipeCreate):
    """A saved recipe returned by the API."""

    recipe_id: int = Field(gt=0)

class InventoryIngredient(BaseModel):
    """Ingredient information received from the inventory service."""

    id: int = Field(gt=0)
    name: str
    mesure_unit: str
