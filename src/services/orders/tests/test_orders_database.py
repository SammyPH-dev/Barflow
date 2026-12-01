import importlib
import sys
from decimal import Decimal
from unittest.mock import Mock

import pytest
from sqlalchemy import Column, Integer, Table, create_engine, text
from sqlalchemy.orm import Session

from services.orders.base import Base
from services.orders.model import Order, OrderItem, OrderStatus


@pytest.fixture
def database_module(monkeypatch):
    module_name = "services.orders.database_connection"
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    sys.modules.pop(module_name, None)
    module = importlib.import_module(module_name)

    yield module

    module.engine.dispose()
    sys.modules.pop(module_name, None)


@pytest.fixture
def db_session():
    employee_table = Table(
        "employes",
        Base.metadata,
        Column("id", Integer, primary_key=True),
    )
    engine = create_engine("sqlite:///:memory:")

    try:
        Base.metadata.create_all(bind=engine)
        with Session(engine) as session:
            yield session
    finally:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.remove(employee_table)
        engine.dispose()


def test_order_and_items_persist_in_database(db_session: Session):
    order = Order(
        table_number="T-04",
        status=OrderStatus.OPEN,
    )
    order.items.append(
        OrderItem(
            recipes_id=1,
            quantity=2,
            unit_price=Decimal("10.00"),
            line_total=Decimal("20.00"),
        )
    )
    db_session.add(order)
    db_session.commit()
    order_id = order.id

    db_session.expunge_all()
    persisted_order = db_session.get(Order, order_id)

    assert persisted_order is not None
    assert persisted_order.table_number == "T-04"
    assert persisted_order.items[0].recipes_id == 1
    assert persisted_order.items[0].line_total == Decimal("20.00")


def test_database_url_is_required(database_module, monkeypatch):
    monkeypatch.delenv("DATABASE_URL")

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        importlib.reload(database_module)


def test_engine_connects_to_configured_database(database_module):
    with database_module.engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar_one() == 1


def test_get_db_closes_session_after_use(database_module, monkeypatch):
    session = Mock()
    session_factory = Mock(return_value=session)
    monkeypatch.setattr(database_module, "SessionLocal", session_factory)

    db_dependency = database_module.get_db()
    assert next(db_dependency) is session

    with pytest.raises(StopIteration):
        next(db_dependency)

    session_factory.assert_called_once_with()
    session.close.assert_called_once_with()