from datetime import datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from ..model import Base, Discount
from ..schema import DiscountBestItem, DiscountBestRequest, DiscountCreate, DiscountUpdate
from ..service import DiscountService

#
@pytest.fixture
def session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    yield factory

    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db(session_factory):
    with session_factory() as session:
        yield session


@pytest.fixture
def client(session_factory, monkeypatch):
    # The connector requires DATABASE_URL at import time. Route requests use
    # the isolated SQLite session factory below, not the connector's engine.
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    from ..database_connector import get_db
    from ..main import app

    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


def make_discount(
    promo_code="SAVE10",
    rate=Decimal("0.10"),
    is_active=True,
    expired_at=datetime(2099, 1, 1),
    recipe_ids=(1,),
):
    return DiscountCreate(
        promo_code=promo_code,
        rate=rate,
        is_active=is_active,
        expired_at=expired_at,
        recipe_ids=list(recipe_ids),
    )


def test_create_schema_normalizes_promo_code():
    discount = make_discount("  summer10  ")

    assert discount.promo_code == "SUMMER10"


@pytest.mark.parametrize("rate", [Decimal("0"), Decimal("-0.01"), Decimal("1.01")])
def test_create_schema_rejects_out_of_range_rate(rate):
    with pytest.raises(ValidationError):
        make_discount(rate=rate)


def test_create_schema_accepts_rate_boundaries():
    assert make_discount(rate=Decimal("0.0001")).rate == Decimal("0.0001")
    assert make_discount(rate=Decimal("1")).rate == Decimal("1")


def test_create_discount_returns_none_for_none_data():
    db = MagicMock(spec=Session)

    result = DiscountService().create_discount(db, data=None)  # pyright: ignore[reportArgumentType]

    assert result is None
    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_create_discount_persists_record(session_factory):
    service = DiscountService()
    with session_factory() as session:
        created = service.create_discount(session, make_discount())
        assert created is not None
        discount_id = created.id

    with session_factory() as verification_session:
        stored = verification_session.get(Discount, discount_id)

        assert stored is not None
        assert stored.promo_code == "SAVE10"
        assert stored.expired_at == datetime(2099, 1, 1)
        assert stored.recipe_ids == [1]


def test_fetch_discount_returns_none_for_missing_id(db):
    assert DiscountService().fetch_discount(db, 999) is None


def test_fetch_all_discounts_returns_records_in_id_order(db):
    service = DiscountService()
    service.create_discount(db, make_discount("SECOND"))
    service.create_discount(db, make_discount("FIRST"))

    discounts = service.fetch_all_discounts(db)

    assert [discount.promo_code for discount in discounts] == ["SECOND", "FIRST"]


def test_update_discount_changes_only_provided_fields(db):
    service = DiscountService()
    discount = service.create_discount(db, make_discount("ORIGINAL", is_active=True))

    assert discount is not None
    new_expiry = datetime(2030, 1, 1)
    updated = service.update_discount(
        db,
        discount.id,
        DiscountUpdate(rate=Decimal("0.25"), expired_at=new_expiry),
    )

    assert updated is not None
    assert updated.promo_code == "ORIGINAL"
    assert updated.rate == Decimal("0.25")
    assert updated.is_active is True
    assert updated.expired_at == new_expiry


def test_update_discount_returns_none_for_missing_id(db):
    result = DiscountService().update_discount(db, 999, DiscountUpdate(rate=Decimal("0.2")))

    assert result is None


def test_delete_discount_removes_record_and_handles_missing_id(db):
    service = DiscountService()
    discount = service.create_discount(db, make_discount())

    assert discount is not None
    assert service.delete_discount(db, discount.id) is True
    assert service.fetch_discount(db, discount.id) is None
    assert service.delete_discount(db, discount.id) is False


def test_discount_api_crud_contract(client):
    collection_url = "/api/v1/discounts/"

    assert client.get(collection_url).status_code == 200
    assert client.get(collection_url).json() == []

    created_response = client.post(
        collection_url,
        json={
            "promo_code": "  api10 ",
            "rate": "0.10",
            "expired_at": "2099-01-01T00:00:00",
            "recipe_ids": [1, 2],
        },
    )
    assert created_response.status_code == 201
    created = created_response.json()
    assert created["promo_code"] == "API10"
    assert created["is_active"] is True
    assert created["created_at"]
    assert created["expired_at"] == "2099-01-01T00:00:00"
    assert created["recipe_ids"] == [1, 2]

    discount_id = created["id"]
    assert client.get(f"/api/v1/discounts/{discount_id}").status_code == 200

    update_response = client.put(
        f"/api/v1/discounts/{discount_id}",
        json={"rate": "0.25"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["rate"] == "0.2500"

    assert len(client.get(collection_url).json()) == 1
    assert client.delete(f"/api/v1/discounts/{discount_id}").json() is True
    assert client.get(f"/api/v1/discounts/{discount_id}").status_code == 404


def test_discount_api_returns_404_for_missing_update_and_delete(client):
    assert client.put(
        "/api/v1/discounts/999",
        json={"is_active": False},
    ).status_code == 404
    assert client.delete("/api/v1/discounts/999").status_code == 404


def test_discount_api_rejects_invalid_create(client):
    response = client.post(
        "/api/v1/discounts/",
        json={"promo_code": "BAD", "rate": "1.5"},
    )

    assert response.status_code == 422


def test_discount_validation_api_returns_discount_and_eligible_recipes(client):
    create_response = client.post(
        "/api/v1/discounts/",
        json={
            "promo_code": "SAVE10",
            "rate": "0.10",
            "expired_at": "2099-01-01T00:00:00",
            "recipe_ids": [1, 2],
        },
    )
    assert create_response.status_code == 201

    response = client.post(
        "/api/v1/discounts/validate",
        json={"promo_code": " save10 ", "recipe_ids": [2, 3]},
    )

    assert response.status_code == 200
    assert response.json() == {
        "id": create_response.json()["id"],
        "rate": "0.1000",
        "eligible_recipe_ids": [2],
    }


def test_find_best_discount_uses_greatest_savings(db):
    service = DiscountService()
    smaller_savings = service.create_discount(
        db,
        make_discount("SMALLER-SAVINGS", rate=Decimal("0.50"), recipe_ids=(1,)),
    )
    greater_savings = service.create_discount(
        db,
        make_discount("GREATER-SAVINGS", rate=Decimal("0.20"), recipe_ids=(2,)),
    )
    service.create_discount(
        db,
        make_discount(
            "INACTIVE",
            rate=Decimal("1.00"),
            is_active=False,
            recipe_ids=(2,),
        ),
    )
    service.create_discount(
        db,
        make_discount(
            "EXPIRED",
            rate=Decimal("1.00"),
            expired_at=datetime(2000, 1, 1),
            recipe_ids=(2,),
        ),
    )

    result = service.find_best_discount(
        db,
        DiscountBestRequest(
            items=[
                DiscountBestItem(recipe_id=1, line_total=Decimal("10.00")),
                DiscountBestItem(recipe_id=2, line_total=Decimal("100.00")),
            ],
        ),
    )

    assert smaller_savings is not None
    assert greater_savings is not None
    assert result is not None
    assert result.id == greater_savings.id
    assert result.eligible_recipe_ids == [2]


def test_find_best_discount_api_returns_null_when_no_discount_applies(client):
    response = client.post(
        "/api/v1/discounts/best",
        json={"items": [{"recipe_id": 1, "line_total": "12.00"}]},
    )

    assert response.status_code == 200
    assert response.json() is None


@pytest.mark.parametrize(
    ("promo_code", "is_active", "expired_at", "discount_recipe_ids", "request_recipe_ids"),
    [
        ("UNKNOWN", None, None, None, [1]),
        ("INACTIVE", False, "2099-01-01T00:00:00", [1], [1]),
        ("EXPIRED", True, "2000-01-01T00:00:00", [1], [1]),
        ("INELIGIBLE", True, "2099-01-01T00:00:00", [1], [2]),
    ],
)
def test_discount_validation_api_rejects_invalid_discounts(
    client,
    promo_code,
    is_active,
    expired_at,
    discount_recipe_ids,
    request_recipe_ids,
):
    if promo_code != "UNKNOWN":
        create_response = client.post(
            "/api/v1/discounts/",
            json={
                "promo_code": promo_code,
                "rate": "0.10",
                "is_active": is_active,
                "expired_at": expired_at,
                "recipe_ids": discount_recipe_ids,
            },
        )
        assert create_response.status_code == 201

    response = client.post(
        "/api/v1/discounts/validate",
        json={
            "promo_code": promo_code,
            "recipe_ids": request_recipe_ids,
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Promo code is invalid, inactive, expired, or not applicable "
        "to the requested recipes."
    )
