"""Database operations for discount records."""

from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from .model import Discount, DiscountRecipe
from .schema import DiscountCreate, DiscountUpdate
from services.discount.model import Discount
from services.discount.schema import DiscountCreate, DiscountUpdate
from .model import Discount, DiscountRecipe
from .schema import (
    DiscountCreate,
    DiscountUpdate,
    DiscountValidateRequest,
    DiscountValidateResponse
)


# Author: Jason

class DiscountService():
    """Create, retrieve, update, and delete discounts using a SQLAlchemy session."""

    def __init__(self) -> None:
        pass

    def create_discount(
            self,
            db: Session,
            data: DiscountCreate
    ) -> Optional[Discount]:
        """Insert a discount and commit it; return ``None`` for missing data."""
        if data is None:
            return None

        discount = Discount(
            rate=data.rate,
            promo_code=data.promo_code,
            is_active=data.is_active,
            expired_at=data.expired_at,
            items=[
                DiscountRecipe(recipe_id=recipe_id)
                for recipe_id in data.recipe_ids
            ],
        )
        db.add(discount)
        db.commit()
        db.flush()
        return discount
    
    def fetch_discount(
            self,
            db: Session,
            discount_id: int,
    ) -> Optional[Discount]:
        """Fetch a discount by primary key, or return ``None`` if not found."""
        return db.get(Discount, discount_id)

    def fetch_all_discounts(
            self,
            db: Session,
    ) -> list[Discount]:
        """Return all discounts ordered by primary key."""
        stmt=select(Discount).order_by(Discount.id)
        return list(db.scalars(stmt).all())

    def update_discount(
            self,
            db: Session,
            discount_id: int,
            data: DiscountUpdate
    ) -> Optional[Discount]:
        """Apply non-``None`` update fields and return the updated discount.

        Returns ``None`` if no discount with the requested ID exists.
        """
        discount=db.get(Discount, discount_id)

        if discount is None:
            return None

        if data.promo_code is not None:
            discount.promo_code = data.promo_code

        if data.rate is not None:
            discount.rate=data.rate

        if data.is_active is not None:
            discount.is_active=data.is_active

        if data.expired_at is not None:
            discount.expired_at = data.expired_at

        db.add(discount)
        db.commit()
        db.refresh(discount)

        return discount

    def delete_discount(
            self,
            db: Session,
            discount_id: int,
    ) -> bool:
        """Delete a discount and return ``False`` when its ID is not found."""
        discount=db.get(Discount, discount_id)

        if discount is None:
            return False

        db.delete(discount)
        db.commit()
        return True

    def validate_discount(
            self,
            db: Session,
            data: DiscountValidateRequest,
    ) -> Optional[DiscountValidateResponse]:
        """Return a valid discount and the requested recipes it applies to."""
        stmt = select(Discount).where(Discount.promo_code == data.promo_code)
        discount = db.scalar(stmt)

        if discount is None or not discount.is_active:
            return None

        now = datetime.now(discount.expired_at.tzinfo)
        if discount.expired_at <= now:
            return None

        assigned_recipe_ids = set(discount.recipe_ids)
        eligible_recipe_ids = [
            recipe_id
            for recipe_id in data.recipe_ids
            if recipe_id in assigned_recipe_ids
        ]

        if not eligible_recipe_ids:
            return None

        return DiscountValidateResponse(
            id=discount.id,
            rate=discount.rate,
            eligible_recipe_ids=eligible_recipe_ids
        )
#