"""SQLAlchemy models for discounts and their associated recipes."""

# Author: Jason

from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

class DiscountType(StrEnum):
    """Supported discount calculation types."""

    PERCENTAGE = "percentage"
    FIXED_AMOUNT = "fixed_amount"


class Discount(Base):
    """Persist a promo code, its amount, expiry, and eligible recipe IDs.

    A discount can be associated with multiple recipes through DiscountRecipe.
    """

    __tablename__ = "discounts"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_discount_amount_positive"),
        CheckConstraint(
            "discount_type != 'percentage' OR amount <= 100",
            name="ck_discount_percentage_amount",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    promo_code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    discount_type: Mapped[DiscountType] = mapped_column(
        Enum(
            DiscountType,
            name="discount_type_enum",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
        ),
        default=DiscountType.FIXED_AMOUNT,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )
    expired_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    items: Mapped[list["DiscountRecipe"]] = relationship(
        back_populates="discount",
        cascade="all, delete-orphan",
    )

    @property
    def recipe_ids(self) -> list[int]:
        """Return the recipe IDs assigned to this discount."""
        return [item.recipe_id for item in self.items]


class DiscountRecipe(Base):
    """Associate a discount with a recipe ID owned by another service."""

    __tablename__ = "discount_recipes"

    discount_id: Mapped[int] = mapped_column(
        ForeignKey("discounts.id", ondelete="CASCADE"),
        primary_key=True,
    )
    recipe_id: Mapped[int] = mapped_column(Integer, primary_key=True)

    discount: Mapped[Discount] = relationship(back_populates="items")
