"""Test HTTP requests using HTTPX's in-memory transport (no network)."""
from unittest import TestCase
from unittest.mock import patch

import httpx
from pydantic import ValidationError

from src.services.recipes.inventory_client import get_inventory_ingredients


class InventoryClientTests(TestCase):
    def call_with_response(self, status=200, payload=None, content=None):
        def respond(request):
            self.assertEqual(str(request.url), "http://gateway.test/api/v1/inventory/ingredients")
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.headers["authorization"], "Bearer test-token")
            self.assertNotIn("x-user-id", request.headers)
            return httpx.Response(status, json=payload) if content is None else httpx.Response(status, content=content)

        # Construct the real client before patching its factory.
        client = httpx.Client(base_url="http://gateway.test", transport=httpx.MockTransport(respond))
        with patch("src.services.recipes.inventory_client.httpx.Client", return_value=client):
            return get_inventory_ingredients("http://gateway.test", "Bearer test-token")

    def test_request_and_validated_response(self):
        result = self.call_with_response(payload={"ingredients": [
            {"id": 1, "name": "Rum", "mesure_unit": "ml", "reorder_threshold": 500},
        ]})
        self.assertEqual(result[0].id, 1)
        self.assertEqual(result[0].mesure_unit, "ml")

    def test_empty_catalog(self):
        self.assertEqual(self.call_with_response(payload={"ingredients": []}), [])

    def test_unsuccessful_response_is_not_treated_as_empty_inventory(self):
        with self.assertRaises(httpx.HTTPStatusError):
            self.call_with_response(status=401, payload={"detail": "Invalid token"})

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            self.call_with_response(content=b"not JSON")

    def test_missing_catalog_key(self):
        with self.assertRaises(KeyError):
            self.call_with_response(payload={})

    def test_invalid_ingredient_shape(self):
        with self.assertRaises(ValidationError):
            self.call_with_response(payload={"ingredients": [{"id": 1}]})
