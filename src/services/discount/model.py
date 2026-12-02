"""SQLAlchemy model for a promo-code discount."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from services.discount.base import Base


class Discount(Base):
    """Persist a normalized promo code, rate, active flag, and creation time.

    The database constraint requires the discount rate to be greater than zero
    and no greater than one.
    """

    __tablename__ = "discounts"
    __table_args__ = (
        CheckConstraint("rate > 0 AND rate <= 1", name="ck_discounts_rate"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    promo_code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
    )
    rate: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )

#