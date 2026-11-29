from fastapi.testclient import TestClient


def test_main_registers_order_routes(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")

    from services.orders.main import app

    with TestClient(app) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "Barflow order api"
    assert "/api/v1/orders/" in schema["paths"]
    assert "/api/v1/orders/{order_id}" in schema["paths"]