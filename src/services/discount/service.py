from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from services.discount.model import Discount
from services.discount.schema import DiscountCreate, DiscountUpdate


class DiscountService():
    def __init__(self) -> None:
        pass

    def create_discount(
            self,
            db: Session,
            data: DiscountCreate
    ) -> Optional[Discount]:
        if data is None:
            return None

        discount = Discount(
            rate=data.rate,
            promo_code=data.promo_code,
            is_active=data.is_active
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
        return db.get(Discount, discount_id)

    def fetch_all_discounts(
            self,
            db: Session,
    ) -> list[Discount]:
        stmt=select(Discount).order_by(Discount.id)
        return list(db.scalars(stmt).all())

    def update_discount(
            self,
            db: Session,
            discount_id: int,
            data: DiscountUpdate
    ) -> Optional[Discount]:
        discount=db.get(Discount, discount_id)

        if discount is None:
            return None

        if data.promo_code is not None:
            discount.promo_code = data.promo_code

        if data.rate is not None:
            discount.rate=data.rate

        if data.is_active is not None:
            discount.is_active=data.is_active


        db.add(discount)
        db.commit()
        db.refresh(discount)

        return discount

    def delete_discount(
            self,
            db: Session,
            discount_id: int,
    ) -> bool:
        discount=db.get(Discount, discount_id)

        if discount is None:
            return False

        db.delete(discount)
        db.commit()
        return True

#