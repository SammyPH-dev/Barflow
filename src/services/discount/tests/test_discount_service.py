from unittest.mock import MagicMock

import pytest
from sqlalchemy.orm import Session

from services.discount.service import DiscountService


def test_create_discount_returns_none_for_none_data():
    db = MagicMock(spec=Session)
    
    result=DiscountService().create_discount(db, data=None) # pyright: ignore[reportArgumentType]

    assert result is None
    db.add.assert_not_called()
    db.flush.assert_not_called()
