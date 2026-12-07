from decimal import Decimal

import pytest
from fastapi import HTTPException
from services.orders.model import Order, OrderItem, OrderStatus
from sqlalchemy.orm import Session
from unittest.mock import MagicMock

from services.orders.schema import (
    DiscountType,
    DiscountValidationResponse,
    OrderCreate,
    OrderItemCreate,
    OrderStatusUpdate,
    OrderitemUpdate,
)
from services.orders.service import (
    OrderService,
    lookup_best_discount,
    lookup_recipe_prices,
)


@pytest.fixture(autouse=True)
def no_automatic_discount_by_default(monkeypatch):
    monkeypatch.setattr(
        "services.orders.service.lookup_best_discount",
        lambda items, authorization: None,
    )


def test_lookup_recipe_prices_uses_one_bulk_request(monkeypatch):
    monkeypatch.setenv("GATEWAY_URL", "http://gateway:8000")
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = [
        {"recipe_id": 1, "base_price": "10.00"},
        {"recipe_id": 2, "base_price": "12.50"},
    ]
    get = MagicMock(return_value=response)
    monkeypatch.setattr("services.orders.service.httpx.get", get)

    prices = lookup_recipe_prices([1, 2, 1], "Bearer test-token")

    assert prices == {
        1: Decimal("10.00"),
        2: Decimal("12.50"),
    }
    get.assert_called_once()
    assert get.call_args.kwargs["params"] == [
        ("recipe_ids", 1),
        ("recipe_ids", 2),
    ]
    assert get.call_args.kwargs["headers"] == {
        "Authorization": "Bearer test-token",
    }


def test_lookup_best_discount_sends_order_line_prices(monkeypatch):
    monkeypatch.setenv("GATEWAY_URL", "http://gateway:8000")
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {
        "id": 7,
        "discount_type": "percentage",
        "amount": "10",
        "eligible_recipe_ids": [1],
    }
    post = MagicMock(return_value=response)
    monkeypatch.setattr("services.orders.service.httpx.post", post)

    result = lookup_best_discount(
        [
            OrderItem(
                order_id=2,
                recipes_id=1,
                quantity=2,
                unit_price=Decimal("10.00"),
                line_total=Decimal("20.00"),
            )
        ],
        "Bearer test-token",
    )

    assert result is not None
    assert result.id == 7
    assert post.call_args.args[0] == "http://gateway:8000/api/v1/discounts/best"
    assert post.call_args.kwargs["json"] == {
        "items": [{"recipe_id": 1, "quantity": 2, "line_total": "20.00"}],
    }
    assert post.call_args.kwargs["headers"] == {
        "Authorization": "Bearer test-token",
    }


def test_create_order_looks_up_unique_recipe_prices_once(monkeypatch):
    db = MagicMock(spec=Session)
    lookup = MagicMock(
        return_value={
            1: Decimal("10.00"),
            2: Decimal("12.50"),
        }
    )
    monkeypatch.setattr("services.orders.service.lookup_recipe_prices", lookup)
    best_discount = MagicMock(
        return_value=DiscountValidationResponse(
            id=9,
            discount_type=DiscountType.PERCENTAGE,
            amount=Decimal("10"),
            eligible_recipe_ids=[2],
        )
    )
    monkeypatch.setattr("services.orders.service.lookup_best_discount", best_discount)

    order = OrderService().create_order(
        db,
        OrderCreate(
            items=[
                OrderItemCreate(recipes_id=1),
                OrderItemCreate(recipes_id=2),
                OrderItemCreate(recipes_id=1),
            ],
        ),
        authorization="Bearer test-token",
        bartender_id=42,
    )

    assert order is not None
    lookup.assert_called_once_with([1, 2], "Bearer test-token")
    assert order.subtotal == Decimal("32.50")
    best_discount.assert_called_once()
    assert order.discount_id == 9
    assert order.discount_amount == Decimal("1.25")
    assert order.tax_gst == Decimal("1.56")
    assert order.tax_qst == Decimal("3.12")
    assert order.total_amount == Decimal("35.93")

def test_create_order_applies_promo_to_initial_items(monkeypatch):
    db = MagicMock(spec=Session)
    monkeypatch.setattr(
        "services.orders.service.lookup_recipe_prices",
        MagicMock(return_value={1: Decimal("10.00")}),
    )
    discount = DiscountValidationResponse(
        id=7,
        discount_type=DiscountType.PERCENTAGE,
        amount=Decimal("10"),
        eligible_recipe_ids=[1],
    )
    monkeypatch.setattr(
        "services.orders.service.lookup_discount",
        MagicMock(return_value=discount),
    )

    order = OrderService().create_order(
        db,
        OrderCreate(
            table_number="T-04",
            promo_code=" save10 ",
            items=[OrderItemCreate(recipes_id=1, quantity=2)],
        ),
        authorization="Bearer test-token",
        bartender_id=42,
    )

    assert order is not None
    assert order.bartender_id == 42
    assert order.status == OrderStatus.IN_PROGRESS
    assert order.discount_id == 7
    assert order.subtotal == Decimal("20.00")
    assert order.discount_amount == Decimal("2.00")
    assert order.tax_gst == Decimal("0.90")
    assert order.tax_qst == Decimal("1.80")
    assert order.total_amount == Decimal("20.70")
    assert len(order.items) == 1
    db.commit.assert_called_once()

def test_create_order_rejects_unknown_promo_before_writing(monkeypatch):
    db = MagicMock(spec=Session)
    monkeypatch.setattr(
        "services.orders.service.lookup_recipe_prices",
        MagicMock(return_value={1: Decimal("10.00")}),
    )
    monkeypatch.setattr(
        "services.orders.service.lookup_discount",
        MagicMock(
            side_effect=HTTPException(
                status_code=400,
                detail="Promo code is invalid",
            )
        ),
    )

    with pytest.raises(HTTPException) as error:
        OrderService().create_order(
            db,
            OrderCreate(
                promo_code="UNKNOWN",
                items=[OrderItemCreate(recipes_id=1)],
            ),
            authorization="Bearer test-token",
            bartender_id=42,
        )

    assert error.value.status_code == 400
    db.add.assert_not_called()
    db.commit.assert_not_called()

def test_apply_discount_recalculates_order_total():
    db = MagicMock(spec=Session)
    discount = DiscountValidationResponse(
        id=7,
        discount_type=DiscountType.PERCENTAGE,
        amount=Decimal("10"),
        eligible_recipe_ids=[1],
    )
    order = Order(
        status=OrderStatus.OPEN,
        subtotal=Decimal("100.00"),
        discount_amount=Decimal("5.00"),
        tax_gst=Decimal("5.00"),
        tax_qst=Decimal("9.98"),
        tip_amount=Decimal("0.00"),
        total_amount=Decimal("114.98"),
    )
    order.items = [
        OrderItem(recipes_id=1, line_total=Decimal("60.00")),
        OrderItem(recipes_id=2, line_total=Decimal("40.00")),
    ]

    applied = OrderService().apply_discount(db, order, discount)

    assert applied is None
    assert order.discount_id == 7
    assert order.discount_amount == Decimal("6.00")
    assert order.tax_gst == Decimal("4.70")
    assert order.tax_qst == Decimal("9.38")
    assert order.total_amount == Decimal("108.08")
    db.commit.assert_not_called()


def test_apply_fixed_discount_is_per_unit_and_capped_by_line_total():
    db = MagicMock(spec=Session)
    discount = DiscountValidationResponse(
        id=8,
        discount_type=DiscountType.FIXED_AMOUNT,
        amount=Decimal("5.00"),
        eligible_recipe_ids=[1, 2],
    )
    order = Order(
        status=OrderStatus.OPEN,
        subtotal=Decimal("16.00"),
        discount_amount=Decimal("0.00"),
        tax_gst=Decimal("0.00"),
        tax_qst=Decimal("0.00"),
        tip_amount=Decimal("0.00"),
        total_amount=Decimal("16.00"),
    )
    order.items = [
        OrderItem(
            recipes_id=1,
            quantity=2,
            line_total=Decimal("10.00"),
        ),
        OrderItem(
            recipes_id=2,
            quantity=3,
            line_total=Decimal("6.00"),
        ),
    ]

    OrderService().apply_discount(db, order, discount)

    assert order.discount_amount == Decimal("16.00")
    assert order.total_amount == Decimal("0.00")


def test_add_order_item_on_valid_recipe(monkeypatch):
    db = MagicMock(spec=Session)
    monkeypatch.setattr(
        "services.orders.service.lookup_recipe_price",
        MagicMock(return_value=Decimal("10.00")),
    )
    monkeypatch.setattr(
        "services.orders.service.lookup_best_discount",
        MagicMock(
            return_value=DiscountValidationResponse(
                id=7,
                discount_type=DiscountType.PERCENTAGE,
                amount=Decimal("10"),
                eligible_recipe_ids=[1],
            )
        ),
    )
    order = Order(
        status=OrderStatus.OPEN,
        subtotal=Decimal("0.00"),
        discount_amount=Decimal("0.00"),
        tax_gst=Decimal("0.00"),
        tax_qst=Decimal("0.00"),
        tip_amount=Decimal("0.00"),
        total_amount=Decimal("0.00"),
    )
    order.items=[]
    db.get.return_value = order

    result = OrderService().add_order_item(
        db,
        order_id=1,
        items=[OrderItemCreate(recipes_id=1, quantity=2)],
        authorization="Bearer test-token",
    )

    assert result is not None
    assert len(result) == 1
    assert result[0].unit_price==Decimal("10.00")
    assert result[0].line_total==Decimal("20.00")
    assert order.status == OrderStatus.IN_PROGRESS
    assert order.subtotal == Decimal("20.00")
    assert order.discount_id == 7
    assert order.discount_amount == Decimal("2.00")
    assert order.tax_gst == Decimal("0.90")
    assert order.tax_qst == Decimal("1.80")
    assert order.total_amount == Decimal("20.70")
    db.commit.assert_called_once()

def test_add_order_rejects_unknown_recipe(monkeypatch):
    db = MagicMock(spec=Session)
    monkeypatch.setattr(
        "services.orders.service.lookup_recipe_price",
        MagicMock(return_value=None),
    )
    order = Order(
        status=OrderStatus.OPEN,
        subtotal=Decimal("0.00"),
        discount_amount=Decimal("0.00"),
        tax_gst=Decimal("0.00"),
        tax_qst=Decimal("0.00"),
        tip_amount=Decimal("0.00"),
        total_amount=Decimal("0.00"),
    )
    order.items=[]
    db.get.return_value = order

    result = OrderService().add_order_item(
        db,
        order_id=1,
        items=[OrderItemCreate(recipes_id=3, quantity=2)],
        authorization="Bearer test-token",
    )

    assert result is None
    assert order.subtotal == Decimal("0.00")
    assert order.total_amount == Decimal("0.00")
    db.commit.assert_not_called()

def test_add_order_items_missing_order():
    db=MagicMock(spec=Session)
    db.get.return_value = None
    result = OrderService().add_order_item(
        db,
        order_id=1,
        items=[],
    )

    assert result is None
    db.commit.assert_not_called()

def test_update_order_item_on_valid_item(monkeypatch):
    db=MagicMock(spec=Session)
    monkeypatch.setattr(
        "services.orders.service.lookup_best_discount",
        MagicMock(
            return_value=DiscountValidationResponse(
                id=7,
                discount_type=DiscountType.PERCENTAGE,
                amount=Decimal("10"),
                eligible_recipe_ids=[1],
            )
        ),
    )
    order = Order(
        status=OrderStatus.OPEN,
        subtotal=Decimal("10.00"),
        discount_amount=Decimal("0.00"),
        tax_gst=Decimal("0.00"),
        tax_qst=Decimal("0.00"),
        tip_amount=Decimal("0.00"),
        total_amount=Decimal("10.00"),
    )
    item = OrderItem(
        order_id=1,
        recipes_id=1,
        quantity=1,
        unit_price=Decimal("10.00"),
        line_total=Decimal("10.00"),
        special_instructions=None,
        order=order,
    )
    db.get.return_value = item

    result = OrderService().update_order_item(
        db,
        order_item_id=1,
        data=OrderitemUpdate(quantity=3),
        authorization="Bearer test-token",
    )
    assert result is item
    assert item.line_total == Decimal("30.00")
    assert order.status == OrderStatus.IN_PROGRESS
    assert order.subtotal == Decimal("30.00")
    assert order.discount_amount == Decimal("3.00")
    assert order.tax_gst == Decimal("1.35")
    assert order.tax_qst == Decimal("2.69")
    assert order.total_amount == Decimal("31.04")
    db.commit.assert_called_once()

def test_update_order_item_on_missing_item():
    db=MagicMock(spec=Session)
    db.get.return_value = None

    with pytest.raises(HTTPException) as error:
        OrderService().update_order_item(
            db,
            order_item_id=1,
            data=OrderitemUpdate(quantity=3),
            authorization="Bearer test-token",
        )
    assert error.value.status_code == 404
    db.flush.assert_not_called()
    db.commit.assert_not_called()

def test_update_order_item_special_instructions_only():
    db=MagicMock(spec=Session)
    order = Order(
        status=OrderStatus.OPEN,
        subtotal=Decimal("20.00"),
        discount_amount=Decimal("0.00"),
        tax_gst=Decimal("0.00"),
        tax_qst=Decimal("0.00"),
        tip_amount=Decimal("0.00"),
        total_amount=Decimal("20.00"),
    )
    item = OrderItem(
        order_id=1,
        recipes_id=1,
        quantity=2,
        unit_price=Decimal("10.00"),
        line_total=Decimal("20.00"),
        special_instructions=None,
        order=order,
    )
    db.get.return_value = item

    result = OrderService().update_order_item(
        db,
        order_item_id=1,
        data=OrderitemUpdate(special_instructions="On the rocks"),
        authorization="Bearer test-token",
    )

    assert result is item
    assert item.special_instructions == "On the rocks"
    assert item.quantity == 2
    assert item.unit_price == Decimal("10.00")
    assert item.line_total == Decimal("20.00")
    assert order.subtotal == Decimal("20.00")
    assert order.tax_gst == Decimal("1.00")
    assert order.tax_qst == Decimal("2.00")
    assert order.total_amount == Decimal("23.00")
    db.commit.assert_called_once()

def test_remove_order_item():
    db=MagicMock(spec=Session)
    order = Order(
        id=1,
        status=OrderStatus.OPEN,
        discount_id=7,
        subtotal=Decimal("20.00"),
        discount_amount=Decimal("2.00"),
        tax_gst=Decimal("0.00"),
        tax_qst=Decimal("0.00"),
        tip_amount=Decimal("0.00"),
        total_amount=Decimal("18.00"),
    )

    item = OrderItem(
        order_id=1,
        recipes_id=1,
        quantity=2,
        unit_price=Decimal("10.00"),
        line_total=Decimal("20.00"),
        special_instructions=None,
        order=order,
    )

    result = OrderService().remove_order_item(
        db,
        item,
        authorization="Bearer test-token",
    )

    assert result is True
    assert item not in order.items
    assert order.discount_id is None
    assert order.discount_amount == Decimal("0.00")
    assert order.subtotal == Decimal("0.00")
    assert order.total_amount == Decimal("0.00")
    db.commit.assert_called_once()

def test_delete_order_without_items():
    db=MagicMock(spec=Session)
    order = Order(
        id=1,
        status=OrderStatus.OPEN,
        subtotal=Decimal("0.00"),
        discount_amount=Decimal("0.00"),
        tax_gst=Decimal("0.00"),
        tax_qst=Decimal("0.00"),
        tip_amount=Decimal("0.00"),
        total_amount=Decimal("0.00"),
    )
    db.get.return_value = order
    result = OrderService().delete_order(db, 1)

    assert result is True
    db.get.assert_called_once_with(Order, 1)
    db.delete.assert_called_once_with(order)
    db.commit.assert_called_once()

def test_delete_order_missing_order():
    db=MagicMock(spec=Session)
    db.get.return_value = None

    result = OrderService().delete_order(db, id=1)

    assert result is False
    db.get.assert_called_once_with(Order, 1)
    db.delete.assert_not_called()
    db.commit.assert_not_called()

def test_update_order_status():
    db=MagicMock(spec=Session)
    order = Order(
        id=1,
        status=OrderStatus.OPEN,
        subtotal=Decimal("0.00"),
        discount_amount=Decimal("0.00"),
        tax_gst=Decimal("0.00"),
        tax_qst=Decimal("0.00"),
        tip_amount=Decimal("0.00"),
        total_amount=Decimal("0.00"),
    )

    db.get.return_value=order
    result = OrderService().update_order_status(
        db,
        order_id=1,
        data=OrderStatusUpdate(status=OrderStatus.IN_PROGRESS, tip_amount=Decimal("5.00")),
    )
    assert result is not None
    assert result.status == OrderStatus.IN_PROGRESS
    assert result.tip_amount == Decimal("5.00")
    db.get.assert_called_once_with(Order, 1)
    db.add.assert_called_once_with(order)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(order)


def test_update_order_status_recalculates_taxes_for_existing_order():
    db = MagicMock(spec=Session)
    order = Order(
        id=1,
        status=OrderStatus.IN_PROGRESS,
        subtotal=Decimal("20.00"),
        discount_amount=Decimal("0.00"),
        tax_gst=Decimal("0.00"),
        tax_qst=Decimal("0.00"),
        tip_amount=Decimal("0.00"),
        total_amount=Decimal("20.00"),
    )
    order.items = [OrderItem(recipes_id=1, line_total=Decimal("20.00"))]
    db.get.return_value = order

    updated = OrderService().update_order_status(
        db,
        order_id=1,
        data=OrderStatusUpdate(status=OrderStatus.COMPLETED),
    )

    assert updated is order
    assert order.tax_gst == Decimal("1.00")
    assert order.tax_qst == Decimal("2.00")
    assert order.total_amount == Decimal("23.00")
    db.commit.assert_called_once()


def test_create_order_with_missing_data_returns_none():
    db = MagicMock(spec=Session)

    result = OrderService().create_order(
        db,
        data=None,  # pyright: ignore[reportArgumentType]
        authorization="Bearer test-token",
        bartender_id=42,
    )

    assert result is None
    db.add.assert_not_called()
    db.commit.assert_not_called()
    db.refresh.assert_not_called()

def test_create_order():
    db=MagicMock(spec=Session)

    result = OrderService().create_order(
        db,
        data=OrderCreate(table_number="1", notes="Test order"),
        authorization="Bearer test-token",
        bartender_id=42,
    )

    assert result is not None
    db.add.assert_called_once()
    created_order=db.add.call_args.args[0]

    assert isinstance(created_order, Order)
    assert result is created_order
    assert result.table_number == "1"
    assert result.status == OrderStatus.OPEN
    assert result.subtotal == Decimal("0.00")
    assert result.notes == "Test order"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(created_order)

def test_create_order_with_invalid_data():
    db=MagicMock(spec=Session)
    result = OrderService().create_order(
        db,
        data=None,  # pyright: ignore[reportArgumentType]
        authorization="Bearer test-token",
        bartender_id=42,
    )

    assert result is None
    db.add.assert_not_called()
    db.commit.assert_not_called()
    db.refresh.assert_not_called()

def test_update_order_status_missing_order_returns_none():
    db = MagicMock(spec=Session)
    db.get.return_value = None

    result = OrderService().update_order_status(
        db,
        order_id=1,
        data=OrderStatusUpdate(status=OrderStatus.IN_PROGRESS),
    )

    assert result is None
    db.add.assert_not_called()
    db.commit.assert_not_called()
    db.refresh.assert_not_called()


