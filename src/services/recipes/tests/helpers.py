"""Shared test data and an isolated application/database fixture."""
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.pool import StaticPool

from src.services.recipes.main import app
from src.services.recipes.schemas import InventoryIngredient


def recipe_payload():
    """Return fresh data so tests cannot accidentally change each other."""
    return {
        "name": "Mojito", "description": "Rum and lime", "image_url": None,
        "base_price": "14.00",
        "ingredient_ids": [
            {"ingredient_id": 1, "quantity": "50.000", "unit": "ml"},
            {"ingredient_id": 11, "quantity": "25.000", "unit": "ml"},
        ],
    }


class RecipeAppTestCase(TestCase):
    """Run real routes, services and DAO against a new SQLite database per test."""

    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        # SQLite requires explicit foreign-key enforcement.
        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, record):
            connection.execute("PRAGMA foreign_keys=ON")

        self.addCleanup(self.engine.dispose)
        # Patch before entering TestClient: lifespan creates only the test tables.
        self.enterContext(patch(
            "src.services.recipes.database_connection.get_engine",
            return_value=self.engine,
        ))
        self.inventory = self.enterContext(patch(
            "src.services.recipes.service.get_inventory_ingredients",
            return_value=[
                InventoryIngredient(id=1, name="Rum", mesure_unit="ml"),
                InventoryIngredient(id=11, name="Lime juice", mesure_unit="ml"),
            ],
        ))
        self.client = self.enterContext(TestClient(app))
        # Deliberately fake: the gateway is simulated, not contacted.
        self.headers = {"Authorization": "Bearer test-token"}

    def create(self, payload=None):
        response = self.client.post(
            "/api/v1/recipes", json=payload or recipe_payload(), headers=self.headers,
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()
