import importlib
import sys

import pytest
from decimal import Decimal
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import Column, Integer, Table, create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


# sets temporary SQLite DATABASE_URL
@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")

    # Ensure app and router use the same test database dependency
    module_names = (
        "services.orders.database_connection",
        "services.orders.router",
        "services.orders.main",
    )
    for module_name in module_names:
        sys.modules.pop(module_name, None)

    database_module = importlib.import_module(
        "services.orders.database_connection"
    )
    order_service_module = importlib.import_module("services.orders.service")
    app_module = importlib.import_module("services.orders.main")

    from services.orders.base import Base

    # A temporary employes tables is registered
    employee_table = Table(
        "employes",
        Base.metadata,
        Column("id", Integer, primary_key=True),
    )

    # Static pol and check_same_thread=False lets FastAPI test client
    # use the in memory SQlite database across threads
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, expire_on_commit=False)

    # dependency overide and cleanup
    def override_get_db():
        with test_session() as session:
            yield session

    app = app_module.app
    app.dependency_overrides[database_module.get_db] = override_get_db
    monkeypatch.setattr(
        order_service_module,
        "lookup_recipe_prices",
        lambda recipe_ids, authorization: {
            recipe_id: Decimal("10.00") for recipe_id in recipe_ids
        },
    )
    monkeypatch.setattr(
        order_service_module,
        "lookup_recipe_price",
        lambda recipe_id, authorization: (
            None if recipe_id == 999 else Decimal("10.00")
        ),
    )
    monkeypatch.setattr(
        order_service_module,
        "lookup_best_discount",
        lambda items, authorization: None,
    )

    def lookup_discount(promo_code, recipe_ids, authorization):
        raise HTTPException(status_code=400, detail="Invalid promo code")

    monkeypatch.setattr(order_service_module, "lookup_discount", lookup_discount)

    try:
        with TestClient(
            app,
            headers={
                "Authorization": "Bearer test-token",
                "X-User-Id": "42",
            },
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(database_module.get_db, None)
        Base.metadata.drop_all(bind=engine)
        Base.metadata.remove(employee_table)
        engine.dispose()
        database_module.engine.dispose()
        for module_name in module_names:
            sys.modules.pop(module_name, None)


def test_create_order_rejects_invalid_recipe_id(client):
    response = client.post(
        "/api/v1/orders/",
        json={"items": [{"recipes_id": 0}]},
    )

    assert response.status_code == 422


def test_create_order_success(client):
    response = client.post(
        "/api/v1/orders/",
        json={
            "table_number": "T-04",
            "notes": "Route test",
            "items": [
                {
                    "recipes_id": 1,
                    "quantity": 2,
                    "special_instructions": "No ice",
                }
            ],
        },
    )

    assert response.status_code == 201
    order = response.json()
    assert order["table_number"] == "T-04"
    assert order["subtotal"] == "20.00"
    assert order["tax_gst"] == "1.00"
    assert order["tax_qst"] == "2.00"
    assert order["total_amount"] == "23.00"
    assert order["items"][0]["recipes_id"] == 1

def test_create_order_rejects_invalid_promo_code(client):
    response = client.post(
        "/api/v1/orders/",
        json={
            "promo_code": "INVALID",
            "items": [{"recipes_id": 1}],
        },
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid promo code"}

def test_get_all_orders_returns_success(client):
    response = client.get(
            "/api/v1/orders/",
        )
    
    assert response.status_code == 200

def test_get_order_by_id_returns_order(client):
    create_response = client.post(
        "/api/v1/orders/",
        json={
            "table_number": "T-04",
            "items": [{"recipes_id": 1, "quantity": 2}],
        },
    )
    assert create_response.status_code == 201
    order_id = create_response.json()["id"]

    response = client.get(f"/api/v1/orders/{order_id}")

    assert response.status_code == 200
    order = response.json()
    assert order["id"] == order_id
    assert order["table_number"] == "T-04"
    assert order["items"][0]["recipes_id"] == 1


def test_get_order_by_id_returns_404_for_missing_order(client):
    response = client.get("/api/v1/orders/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Order not found"}


def test_update_order_status_and_tip(client):
    create_response = client.post(
        "/api/v1/orders/",
        json={
            "table_number": "T-04",
            "items": [{"recipes_id": 1, "quantity": 2}],
        },
    )
    assert create_response.status_code == 201
    order_id = create_response.json()["id"]

    response = client.put(
        f"/api/v1/orders/{order_id}",
        json={"status": "IN_PROGRESS", "tip_amount": "5.00"},
    )

    assert response.status_code == 200
    order = response.json()
    assert order["id"] == order_id
    assert order["status"] == "IN_PROGRESS"
    assert order["tip_amount"] == "5.00"
    assert order["total_amount"] == "28.00"


def test_update_order_status_returns_404_for_missing_order(client):
    response = client.put(
        "/api/v1/orders/999",
        json={"status": "COMPLETED"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Order not found"}


def test_add_order_item_success(client):
    create_response = client.post(
        "/api/v1/orders/",
        json={"table_number": "T-04"},
    )
    assert create_response.status_code == 201
    order_id = create_response.json()["id"]

    response = client.post(
        f"/api/v1/orders/{order_id}/order_items/",
        json={
            "recipes_id": 1,
            "quantity": 2,
            "special_instructions": "No ice",
        },
    )

    assert response.status_code == 201
    item = response.json()
    assert item["order_id"] == order_id
    assert item["recipes_id"] == 1
    assert item["quantity"] == 2
    assert item["unit_price"] == "10.00"
    assert item["line_total"] == "20.00"

    order_response = client.get(f"/api/v1/orders/{order_id}")
    assert order_response.status_code == 200
    saved_order = order_response.json()
    assert saved_order["tax_gst"] == "1.00"
    assert saved_order["tax_qst"] == "2.00"
    assert saved_order["total_amount"] == "23.00"


def test_add_order_item_returns_404_for_unknown_recipe(client):
    create_response = client.post(
        "/api/v1/orders/",
        json={"table_number": "T-04"},
    )
    assert create_response.status_code == 201
    order_id = create_response.json()["id"]

    response = client.post(
        f"/api/v1/orders/{order_id}/order_items/",
        json={"recipes_id": 999, "quantity": 1},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Order or recipe not found"}


def test_delete_order_by_id_returns_true(client):
    create_response = client.post(
        "/api/v1/orders/",
        json={
            "table_number": "T-04",
            "items": [{"recipes_id": 1, "quantity": 1}],
        },
    )
    assert create_response.status_code == 201
    order_id = create_response.json()["id"]

    response = client.delete(f"/api/v1/orders/{order_id}")

    assert response.status_code == 200
    assert response.json() is True
    assert client.get(f"/api/v1/orders/{order_id}").status_code == 404


def test_delete_order_item_by_id_returns_true(client):
    create_response = client.post(
        "/api/v1/orders/",
        json={
            "table_number": "T-04",
            "items": [{"recipes_id": 1, "quantity": 1}],
        },
    )
    assert create_response.status_code == 201
    created_order = create_response.json()
    order_id = created_order["id"]
    order_item_id = created_order["items"][0]["id"]

    response = client.delete(f"/api/v1/orders/order_items/{order_item_id}")

    assert response.status_code == 200
    assert response.json() is True
    order_response = client.get(f"/api/v1/orders/{order_id}")
    assert order_response.status_code == 200
    order = order_response.json()
    assert order["items"] == []
    assert order["subtotal"] == "0.00"
    assert order["total_amount"] == "0.00"
