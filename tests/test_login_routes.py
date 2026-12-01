import pytest
from fastapi.testclient import TestClient

from src.gateway import config as gateway_config
from src.gateway.auth import read_user
from src.services.login.local_settings import JWT_SECRET_KEY
from src.services.login.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_login_returns_gateway_compatible_token_and_me_returns_user(
    client, monkeypatch
):
    monkeypatch.setattr(gateway_config, "JWT_SECRET_KEY", JWT_SECRET_KEY)
    login_response = client.post(
        "/api/v1/login",
        json={"email": "sammy@barflow.com", "password": "1234"},
    )

    assert login_response.status_code == 200
    login_data = login_response.json()
    assert login_data["authenticated"] is True
    assert login_data["email"] == "sammy@barflow.com"
    assert login_data["role"] == "manager"
    assert login_data["token_type"] == "bearer"
    assert login_data["access_token"]
    assert read_user(f"Bearer {login_data['access_token']}") == (
        str(login_data["id"]),
        "manager",
    )

    me_response = client.get(
        "/api/v1/login/me",
        headers={"Authorization": f"Bearer {login_data['access_token']}"},
    )

    assert me_response.status_code == 200
    assert me_response.json() == {
        "id": login_data["id"],
        "email": "sammy@barflow.com",
        "name": "Sammy Panthaleon-Hernandez",
        "role": "manager",
    }


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("sammy@barflow.com", "wrong-password"),
        ("unknown@barflow.com", "1234"),
    ],
)
def test_login_rejects_invalid_credentials(client, email, password):
    response = client.post(
        "/api/v1/login",
        json={"email": email, "password": password},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Email or password is incorrect."


def test_login_rejects_invalid_email(client):
    response = client.post(
        "/api/v1/login",
        json={"email": "not-an-email", "password": "1234"},
    )

    assert response.status_code == 422


def test_recent_users_returns_user_list(client):
    response = client.get("/api/v1/login/recent-users")

    assert response.status_code == 200
    assert isinstance(response.json()["recent_users"], list)
    assert len(response.json()["recent_users"]) <= 4


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer not-a-valid-token"},
    ],
)
def test_me_rejects_missing_or_invalid_token(client, headers):
    response = client.get("/api/v1/login/me", headers=headers)

    assert response.status_code == 401


def test_cors_allows_get_and_authorization_header(client):
    response = client.options(
        "/api/v1/login/me",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )

    assert response.status_code == 200
    assert "GET" in response.headers["access-control-allow-methods"]
    assert "authorization" in response.headers["access-control-allow-headers"].lower()
