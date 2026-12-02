"""Check transaction rollback against an isolated database."""
from unittest.mock import patch
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.services.recipes import dao
from src.services.recipes.models import RecipeModel, RecipeIngredientModel
from src.services.recipes.schemas import RecipeCreate
from .helpers import RecipeAppTestCase, recipe_payload


class DaoTests(RecipeAppTestCase):
    def test_create_failure_rolls_back_flushed_records(self):
        with Session(self.engine) as session:
            def fail_commit():
                session.flush()
                raise RuntimeError("Simulated failure before commit")
            with patch.object(session, "commit", side_effect=fail_commit):
                with self.assertRaisesRegex(RuntimeError, "Simulated failure"):
                    dao.create_recipe(session, RecipeCreate(**recipe_payload()))
            self.assertEqual(session.scalars(select(RecipeModel)).all(), [])
            self.assertEqual(session.scalars(select(RecipeIngredientModel)).all(), [])
            # The same session remains usable after rollback.
            self.assertIsNotNone(dao.create_recipe(session, RecipeCreate(**recipe_payload())).recipe_id)

    def test_update_failure_restores_original_ingredients_after_flush(self):
        saved = self.create()
        data = recipe_payload()
        data["name"] = "Must roll back"
        data["ingredient_ids"] = data["ingredient_ids"][:1]
        with Session(self.engine) as session:
            def fail_commit():
                session.flush()
                raise RuntimeError("Simulated update failure")
            with patch.object(session, "commit", side_effect=fail_commit):
                with self.assertRaisesRegex(RuntimeError, "Simulated update failure"):
                    dao.update_recipe(session, saved["recipe_id"], RecipeCreate(**data))
        result = self.client.get(f"/api/v1/recipes/{saved['recipe_id']}")
        self.assertEqual(result.json(), saved)

    def test_empty_filter_lists_match_nothing(self):
        self.create()
        with Session(self.engine) as session:
            self.assertEqual(dao.get_recipes(session, ingredient_ids=[]), [])
            self.assertEqual(dao.get_recipes(session, recipe_ids=[]), [])
