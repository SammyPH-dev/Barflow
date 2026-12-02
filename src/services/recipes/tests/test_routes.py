"""Exercise HTTP behavior through the real service/DAO/database layers."""
from unittest.mock import patch
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.services.recipes.models import RecipeIngredientModel
from .helpers import RecipeAppTestCase, recipe_payload


class RouteTests(RecipeAppTestCase):
    def test_health_and_empty_catalog(self):
        self.assertEqual(self.client.get("/api/v1/recipes/health").json(), {"status": "ok"})
        self.assertEqual(self.client.get("/api/v1/recipes").json(), [])

    def test_create_and_read_with_all_ingredients(self):
        saved = self.create()
        response = self.client.get(f"/api/v1/recipes/{saved['recipe_id']}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), saved)
        self.assertEqual(len(saved["ingredient_ids"]), 2)
        self.assertEqual(saved["base_price"], "14.00")

    def test_recipe_and_ingredient_filters(self):
        first = self.create()
        data = recipe_payload()
        data["name"] = "Rum only"
        data["ingredient_ids"] = data["ingredient_ids"][:1]
        second = self.create(data)
        for params, expected in [
            ([], [first, second]),
            ([("ingredient_ids", 1), ("ingredient_ids", 11)], [first, second]),
            ([("ingredient_ids", 11)], [first]),
            ([("ingredient_ids", 999)], []),
            ([("recipe_ids", second["recipe_id"]), ("recipe_ids", 999)], [second]),
            ([("recipe_ids", second["recipe_id"]), ("ingredient_ids", 11)], []),
            ([("recipe_ids", first["recipe_id"]), ("ingredient_ids", 11)], [first]),
        ]:
            with self.subTest(params=params):
                result = self.client.get("/api/v1/recipes", params=params)
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.json(), expected)

    def test_update_replaces_ingredients_and_keeps_id(self):
        saved = self.create()
        data = recipe_payload()
        data.update(name="Updated", base_price="15.00")
        data["ingredient_ids"] = data["ingredient_ids"][:1]
        data["ingredient_ids"][0]["quantity"] = "60.000"
        url = f"/api/v1/recipes/{saved['recipe_id']}"
        response = self.client.put(url, json=data, headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["recipe_id"], saved["recipe_id"])
        self.assertEqual(response.json()["name"], "Updated")
        self.assertEqual(response.json()["ingredient_ids"], data["ingredient_ids"])
        self.assertEqual(self.client.get(url).json(), response.json())
        # Verify the removed ingredient row is really deleted, not merely hidden.
        with Session(self.engine) as session:
            rows = session.scalars(select(RecipeIngredientModel)).all()
            self.assertEqual([row.ingredient_id for row in rows], [1])

    def test_missing_recipe_returns_404_without_inventory_call(self):
        self.assertEqual(self.client.get("/api/v1/recipes/999").status_code, 404)
        result = self.client.put("/api/v1/recipes/999", json=recipe_payload(), headers=self.headers)
        self.assertEqual(result.status_code, 404)
        self.inventory.assert_not_called()

    def test_missing_or_wrong_authentication_does_not_save(self):
        for headers in [{}, {"Authorization": "Basic abc"}, {"Authorization": "Bearer"}]:
            with self.subTest(headers=headers):
                result = self.client.post("/api/v1/recipes", json=recipe_payload(), headers=headers)
                self.assertEqual(result.status_code, 401)
                self.assertEqual(result.headers["www-authenticate"], "Bearer")
        self.inventory.assert_not_called()
        self.assertEqual(self.client.get("/api/v1/recipes").json(), [])

    def test_swagger_declares_bearer_security(self):
        schema = self.client.get("/openapi.json").json()
        scheme = schema["components"]["securitySchemes"]["HTTPBearer"]
        self.assertEqual(scheme["scheme"], "bearer")
        for path, method in [("/api/v1/recipes", "post"), ("/api/v1/recipes/{recipe_id}", "put")]:
            operation = schema["paths"][path][method]
            self.assertIn({"HTTPBearer": []}, operation["security"])
            self.assertFalse(any(p["name"].lower() == "authorization" for p in operation.get("parameters", [])))

    def test_schema_rejections_do_not_contact_inventory(self):
        for change in ["duplicate", "precision"]:
            with self.subTest(change=change):
                data = recipe_payload()
                if change == "duplicate":
                    data["ingredient_ids"].append(data["ingredient_ids"][0].copy())
                else:
                    data["ingredient_ids"][0]["quantity"] = "0.0001"
                result = self.client.post("/api/v1/recipes", json=data, headers=self.headers)
                self.assertEqual(result.status_code, 422)
        self.inventory.assert_not_called()
        self.assertEqual(self.client.get("/api/v1/recipes").json(), [])

    def test_inventory_validation_rejects_create_and_preserves_update(self):
        saved = self.create()
        url = f"/api/v1/recipes/{saved['recipe_id']}"
        for field, value, detail in [
            ("ingredient_id", 999999, "Ingredient 999999 does not exist."),
            ("unit", "g", "Ingredient 1 must use 'ml' as its unit."),
        ]:
            with self.subTest(field=field):
                data = recipe_payload()
                data["name"] = "Must not be saved"
                data["ingredient_ids"][0][field] = value
                for method, target in [("post", "/api/v1/recipes"), ("put", url)]:
                    response = self.client.request(method, target, json=data, headers=self.headers)
                    self.assertEqual(response.status_code, 422)
                    self.assertEqual(response.json()["detail"], detail)
                self.assertEqual(self.client.get(url).json(), saved)
                self.assertEqual(self.client.get("/api/v1/recipes").json(), [saved])

    def test_gateway_configuration_and_token_forwarding(self):
        with patch.dict("os.environ", {"GATEWAY_URL": "http://gateway.test:8000"}):
            self.create()
        self.inventory.assert_called_once_with(
            gateway_url="http://gateway.test:8000", authorization="Bearer test-token",
        )

    def test_upstream_failures_never_change_database(self):
        saved = self.create()
        url = f"/api/v1/recipes/{saved['recipe_id']}"
        request = httpx.Request("GET", "http://gateway.test/api/v1/inventory/ingredients")
        failures = [
            (httpx.ReadTimeout("timeout", request=request), 504),
            (httpx.ConnectError("offline", request=request), 503),
            (ValueError("bad JSON"), 502),
            (KeyError("ingredients"), 502),
            (TypeError("wrong response structure"), 502),
        ]
        for code in [401, 403, 404, 500, 503]:
            response = httpx.Response(code, request=request)
            failures.append((httpx.HTTPStatusError("upstream detail", request=request, response=response), code if code in (401, 403) else 502))
        for error, expected in failures:
            with self.subTest(error=type(error).__name__, status=expected):
                self.inventory.side_effect = error
                for method, target in [("post", "/api/v1/recipes"), ("put", url)]:
                    result = self.client.request(method, target, json=recipe_payload(), headers=self.headers)
                    self.assertEqual(result.status_code, expected, result.text)
                    self.assertNotIn("upstream detail", result.text)
                    if expected == 401:
                        self.assertEqual(result.headers["www-authenticate"], "Bearer")
                self.assertEqual(self.client.get("/api/v1/recipes").json(), [saved])
