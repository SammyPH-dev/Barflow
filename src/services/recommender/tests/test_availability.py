"""Availability regression tests: all HTTP calls are replaced with local mocks.

Run: python -m pytest -o addopts='' src/services/recommender/tests/test_availability.py
"""
import os
import unittest
from datetime import date, timedelta
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.services.recommender import recipe_client, router, service
from src.services.recommender.main import app
from src.services.recommender.schemas import Recipe, Stock

TOKEN = "Bearer test-token"
GATEWAY = "http://gateway.test"
PREFIX = "/api/v1/recommendations"


def make_recipe(recipe_id=1, ingredient_id=23, quantity="5", unit="g"):
    """A complete recipe, including the display fields needed by the cards."""
    return Recipe(recipe_id=recipe_id, name=f"Drink {recipe_id}",
                  description="Fresh mint", image_url="mint.png", base_price="12.00",
                  ingredient_ids=[dict(ingredient_id=ingredient_id, quantity=quantity, unit=unit)])


def make_stock(ingredient_id=23, quantity="10", expiry=None, unit="g"):
    return Stock(ingredient_id=ingredient_id, name="Mint", mesure_unit=unit,
                 usable_quantity=quantity, reorder_threshold="0",
                 below_threshold=False, next_expiry=expiry)


@pytest.mark.parametrize("quantities,expected", [
    (["5", "4.999"], [True, False]),
    (["0", "0"], [False, False]),
    (["10", "10"], [True, True]),
])
def test_available_route_preserves_every_recipe_once(quantities, expected):
    recipes = [make_recipe(1, 23), make_recipe(2, 24)]
    stocks = [make_stock(23, quantities[0]), make_stock(24, quantities[1])]
    before = [s.model_dump() for s in stocks]
    with patch.object(router, "get_all_recipes", AsyncMock(return_value=recipes)) as lookup, \
         patch.object(router, "get_stocks", AsyncMock(return_value=stocks)) as inventory, \
         TestClient(app) as client:
        response = client.get(PREFIX + "/available", headers={"Authorization": TOKEN})
    assert response.status_code == 200
    assert response.json() == [dict(r.model_dump(mode="json"), is_available=flag)
                               for r, flag in zip(recipes, expected)]
    lookup.assert_awaited_once_with(authorization=TOKEN)
    # All-drinks availability must NOT request an expiry cutoff.
    inventory.assert_awaited_once_with(authorization=TOKEN)
    assert [s.model_dump() for s in stocks] == before


@pytest.mark.parametrize("recipes,stocks,expected", [
    ([make_recipe()], [], [False]),
    ([], [make_stock()], []),
    ([make_recipe(unit="ml")], [make_stock()], [False]),
])
def test_available_route_empty_inputs_and_unit_mismatch(recipes, stocks, expected):
    with patch.object(router, "get_all_recipes", AsyncMock(return_value=recipes)), \
         patch.object(router, "get_stocks", AsyncMock(return_value=stocks)), TestClient(app) as client:
        response = client.get(PREFIX + "/available", headers={"Authorization": TOKEN})
    assert response.status_code == 200
    assert [row["is_available"] for row in response.json()] == expected


def test_available_route_requires_bearer_before_fetching_data():
    with patch.object(router, "get_all_recipes", AsyncMock()) as lookup, \
         patch.object(router, "get_stocks", AsyncMock()) as inventory, TestClient(app) as client:
        response = client.get(PREFIX + "/available")
    assert response.status_code == 401
    lookup.assert_not_awaited()
    inventory.assert_not_awaited()


def test_upstream_failure_is_not_reported_as_empty_catalog():
    with patch.object(router, "get_all_recipes", AsyncMock(side_effect=RuntimeError("offline"))), \
         patch.object(router, "get_stocks", AsyncMock()), \
         TestClient(app, raise_server_exceptions=False) as client:
        response = client.get(PREFIX + "/available", headers={"Authorization": TOKEN})
    assert response.status_code == 500


@pytest.mark.parametrize("suffix,target", [
    ("/expiring_stocks", "get_stocks"),
    ("/expiring_recipes", "get_expiring_recipe_recommendations"),
])
def test_expiry_routes_keep_seven_day_cutoff(suffix, target):
    with patch.object(router, target, AsyncMock(return_value=[])) as lookup, TestClient(app) as client:
        response = client.get(PREFIX + suffix, headers={"Authorization": TOKEN})
    assert response.status_code == 200
    assert response.json() == []
    lookup.assert_awaited_once_with(authorization=TOKEN, cutoff=7)


# unittest's async runner avoids requiring pytest-asyncio.


class AvailabilityServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_stock_without_cutoff_keeps_undated_and_distant_stock(self):
        rows = [make_stock(), make_stock(24, expiry=date.today() + timedelta(days=30))]
        with patch.dict(os.environ, {"GATEWAY_URL": GATEWAY}), \
             patch.object(service, "get_inventory_stock", AsyncMock(return_value=rows)) as lookup:
            self.assertEqual(await service.get_stocks(TOKEN), rows)
        lookup.assert_awaited_once_with(gateway_url=GATEWAY, authorization=TOKEN)

    async def test_stock_with_cutoff_includes_boundaries(self):
        today = date(2026, 12, 5)
        class FixedDate(date):
            @classmethod
            def today(cls):
                return today
        rows = [make_stock(i, expiry=today + timedelta(days=d))
                for i, d in enumerate([-1, 0, 7, 8])]
        rows += [make_stock(9), make_stock(10, "0", today)]
        with patch.object(service, "date", FixedDate), \
             patch.object(service, "get_inventory_stock", AsyncMock(return_value=rows)):
            result = await service.get_stocks(TOKEN, cutoff=7)
        self.assertEqual([s.ingredient_id for s in result], [1, 2])

    async def test_all_recipes_service_forwards_gateway_and_token(self):
        recipes = [make_recipe()]
        with patch.dict(os.environ, {"GATEWAY_URL": GATEWAY}), \
             patch.object(recipe_client, "get_all_recipes", AsyncMock(return_value=recipes)) as lookup:
            self.assertEqual(await service.get_all_recipes(TOKEN), recipes)
        lookup.assert_awaited_once_with(gateway_url=GATEWAY, authorization=TOKEN)

    async def test_expiry_flow_checks_nonexpiring_ingredients_too(self):
        today = date.today()
        recipe = make_recipe()
        recipe.ingredient_ids.append(dict_to_ingredient(1, "50", "ml"))
        rows = [make_stock(expiry=today), make_stock(1, "50", unit="ml")]
        with patch.dict(os.environ, {"GATEWAY_URL": GATEWAY}), \
             patch.object(service, "get_inventory_stock", AsyncMock(return_value=rows)) as inventory, \
             patch.object(recipe_client, "get_recipes_containing", AsyncMock(return_value=[recipe])) as lookup:
            result = await service.get_expiring_recipe_recommendations(authorization=TOKEN, cutoff=7)
        self.assertEqual([r.recipe_id for r in result], [1])
        self.assertIn("today", result[0].reason)
        inventory.assert_awaited_once_with(gateway_url=GATEWAY, authorization=TOKEN)
        lookup.assert_awaited_once_with(gateway_url=GATEWAY, authorization=TOKEN, ingredient_ids=[23])

    async def test_combined_flow_shares_stock_and_preserves_popular_results(self):
        from src.services.recommender.schemas import PopularDrink
        rows = [make_stock()]
        popular = [PopularDrink(recipe_id=1, name="Mint", base_price="12", quantity_ordered=5)]
        with patch.object(service, "get_inventory_stock", AsyncMock(return_value=rows)) as inventory, \
             patch.object(service, "get_expiring_recipe_recommendations", AsyncMock(return_value=[])) as expiry, \
             patch.object(service, "get_popular_drink_recommendations", AsyncMock(return_value=popular)) as sales:
            result = await service.get_recommendations(TOKEN)
        inventory.assert_awaited_once()
        expiry.assert_awaited_once_with(rows, authorization=TOKEN, cutoff=7)
        sales.assert_awaited_once_with(rows, authorization=TOKEN)
        self.assertEqual(result.popular_drinks, popular)

    async def test_recipe_client_parses_catalog_and_forwards_auth(self):
        payload = [make_recipe().model_dump(mode="json")]
        async def handler(request):
            self.assertEqual(request.url.path, "/api/v1/recipes")
            self.assertEqual(request.url.query, b"")
            self.assertEqual(request.headers["Authorization"], TOKEN)
            return httpx.Response(200, json=payload)
        client = httpx.AsyncClient(base_url=GATEWAY, transport=httpx.MockTransport(handler))
        with patch.object(recipe_client.httpx, "AsyncClient", return_value=client):
            result = await recipe_client.get_all_recipes(GATEWAY, TOKEN)
        self.assertEqual(result, [make_recipe()])

    async def test_recipe_client_rejects_http_errors_and_invalid_payloads(self):
        for status, payload, error in [(401, {"detail": "Invalid token"}, httpx.HTTPStatusError),
                                        (200, [{}], ValidationError), (503, {}, httpx.HTTPStatusError)]:
            with self.subTest(status=status):
                client = httpx.AsyncClient(base_url=GATEWAY, transport=httpx.MockTransport(
                    lambda request: httpx.Response(status, json=payload)))
                with patch.object(recipe_client.httpx, "AsyncClient", return_value=client):
                    with self.assertRaises(error):
                        await recipe_client.get_all_recipes(GATEWAY, TOKEN)

    async def test_recipe_client_accepts_empty_catalog(self):
        client = httpx.AsyncClient(base_url=GATEWAY, transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json=[])))
        with patch.object(recipe_client.httpx, "AsyncClient", return_value=client):
            self.assertEqual(await recipe_client.get_all_recipes(GATEWAY, TOKEN), [])


def dict_to_ingredient(ingredient_id, quantity, unit):
    from src.services.recommender.schemas import RecipeIngredient
    return RecipeIngredient(ingredient_id=ingredient_id, quantity=quantity, unit=unit)
