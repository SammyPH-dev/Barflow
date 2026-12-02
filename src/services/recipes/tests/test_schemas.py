"""Validate request boundaries without accessing a database."""
from decimal import Decimal
from unittest import TestCase
from pydantic import ValidationError

from src.services.recipes.schemas import RecipeCreate, RecipeResponse
from .helpers import recipe_payload


class SchemaTests(TestCase):
    def test_valid_values_are_trimmed_and_decimals_preserved(self):
        data = recipe_payload()
        data["name"] = "  Mojito  "
        data["ingredient_ids"][0]["unit"] = " ml "
        recipe = RecipeCreate(**data)
        self.assertEqual(recipe.name, "Mojito")
        self.assertEqual(recipe.ingredient_ids[0].unit, "ml")
        self.assertEqual(recipe.base_price, Decimal("14.00"))
        self.assertEqual(recipe.ingredient_ids[0].quantity, Decimal("50.000"))

    def test_invalid_recipe_fields(self):
        for field, value in [
            ("name", "   "), ("name", "x" * 101),
            ("base_price", "-1"), ("base_price", "1.001"),
            ("base_price", "100000000.00"), ("ingredient_ids", []),
        ]:
            with self.subTest(field=field, value=value):
                data = recipe_payload()
                data[field] = value
                with self.assertRaises(ValidationError):
                    RecipeCreate(**data)

    def test_invalid_ingredient_fields(self):
        for field, value in [
            ("ingredient_id", 0), ("ingredient_id", -1),
            ("quantity", "0"), ("quantity", "-1"),
            ("quantity", "0.0001"), ("quantity", "1000000000.000"),
            ("unit", "   "), ("unit", "x" * 21),
        ]:
            with self.subTest(field=field, value=value):
                data = recipe_payload()
                data["ingredient_ids"][0][field] = value
                with self.assertRaises(ValidationError):
                    RecipeCreate(**data)

    def test_duplicate_ingredients_are_rejected(self):
        data = recipe_payload()
        data["ingredient_ids"].append(data["ingredient_ids"][0].copy())
        with self.assertRaisesRegex(ValidationError, "only once"):
            RecipeCreate(**data)

    def test_defaults_and_response_id(self):
        data = recipe_payload()
        del data["description"]
        del data["image_url"]
        recipe = RecipeCreate(**data)
        self.assertEqual(recipe.description, "")
        self.assertIsNone(recipe.image_url)
        response = RecipeResponse(recipe_id=1, **recipe.model_dump())
        self.assertEqual(response.model_dump(mode="json")["base_price"], "14.00")
        with self.assertRaises(ValidationError):
            RecipeResponse(recipe_id=0, **recipe.model_dump())
