from decimal import Decimal

from pydantic import BaseModel, Field


class RecipeIngredient(BaseModel):
    """An ingredient and the quantity needed for one serving."""

    ingredient_id: int = Field(gt=0)
    quantity: Decimal = Field(gt=0)
    unit: str = Field(min_length=1)

class RecipeCreate(BaseModel):
    """Data required to create a drink recipe."""

    name: str = Field(min_length=1)
    description: str = Field(default="")
    image_url: str | None = None
    base_price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    ingredient_ids: list[RecipeIngredient] = Field(min_length=1)

class RecipeResponse(RecipeCreate):
    """A saved recipe returned by the API."""

    recipe_id: int = Field(gt=0)
