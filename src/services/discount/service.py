"""Database operations for discount records."""

from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .model import Discount, DiscountRecipe, DiscountType
from .schema import (
    DiscountBestItem,
    DiscountBestRequest,
    DiscountCreate,
    DiscountUpdate,
    DiscountValidateRequest,
    DiscountValidateResponse,
)


# Author: Jason

def _calculate_savings(
    discount_type: DiscountType,
    amount: Decimal,
    items: list[DiscountBestItem],
) -> Decimal:
    """Calculate rounded savings capped by the eligible line totals."""
    eligible_subtotal = sum(
        (item.line_total for item in items),
        start=Decimal("0.00"),
    )
    if discount_type == DiscountType.PERCENTAGE:
        savings = eligible_subtotal * amount / Decimal("100")
    else:
        savings = sum(
            (
                min(amount * item.quantity, item.line_total)
                for item in items
            ),
            start=Decimal("0.00"),
        )

    return min(savings, eligible_subtotal).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


class DiscountService():
    """Create, retrieve, update, and delete discounts using a SQLAlchemy session."""

    def __init__(self) -> None:
        """Initialize a stateless discount service."""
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
            promo_code=data.promo_code,
            discount_type=data.discount_type,
            amount=data.amount,
            is_active=data.is_active,
            expired_at=data.expired_at,
            items=[
                DiscountRecipe(recipe_id=recipe_id)
                for recipe_id in data.recipe_ids
            ],
        )
        db.add(discount)
        db.commit()
        db.refresh(discount)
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

        discount_type = data.discount_type or discount.discount_type
        amount = data.amount if data.amount is not None else discount.amount
        if (
            discount_type == DiscountType.PERCENTAGE
            and amount > Decimal("100")
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Percentage discounts cannot exceed 100",
            )
        if data.promo_code is not None:
            discount.promo_code = data.promo_code
        discount.discount_type = discount_type
        discount.amount = amount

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
        eligible_recipe_ids: list[int] = [
            recipe_id
            for recipe_id in data.recipe_ids
            if recipe_id in assigned_recipe_ids
        ]

        if not eligible_recipe_ids:
            return None

        return DiscountValidateResponse(
            id=discount.id,
            discount_type=discount.discount_type,
            amount=discount.amount,
            eligible_recipe_ids=eligible_recipe_ids
        )

    def find_best_discount(
            self,
            db: Session,
            data: DiscountBestRequest,
    ) -> Optional[DiscountValidateResponse]:
        """Return the active discount that saves the most on these order lines."""
        best: tuple[Decimal, int, DiscountValidateResponse] | None = None

        for discount in self.fetch_all_discounts(db):
            if not discount.is_active:
                continue
            now = datetime.now(discount.expired_at.tzinfo)
            if discount.expired_at <= now:
                continue

            assigned_recipe_ids = set(discount.recipe_ids)
            eligible_recipe_ids = list(dict.fromkeys(
                item.recipe_id
                for item in data.items
                if item.recipe_id in assigned_recipe_ids
            ))
            if not eligible_recipe_ids:
                continue

            eligible_items = [
                item
                for item in data.items
                if item.recipe_id in assigned_recipe_ids
            ]
            savings = _calculate_savings(
                discount.discount_type,
                discount.amount,
                eligible_items,
            )
            candidate = (
                savings,
                -discount.id,
                DiscountValidateResponse(
                    id=discount.id,
                    discount_type=discount.discount_type,
                    amount=discount.amount,
                    eligible_recipe_ids=eligible_recipe_ids,
                ),
            )
            if best is None or candidate[:2] > best[:2]:
                best = candidate

        return best[2] if best is not None else None