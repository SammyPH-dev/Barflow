"""SQLAlchemy models for discounts and their associated recipes."""

# Author: Jason

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Discount(Base):
    """Persist a promo code and its rate, active state, and creation time.

    A discount can be associated with multiple recipes through DiscountRecipe.
    The database constraint requires the rate to be greater than zero and no
    greater than one.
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
    expired_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    items: Mapped[list["DiscountRecipe"]] = relationship(
        back_populates="discount",
        cascade="all, delete-orphan",
    )

    @property
    def recipe_ids(self) -> list[int]:
        """Return the recipe IDs associated with this discount."""
        return [item.recipe_id for item in self.items]


class DiscountRecipe(Base):
    """Associate a discount with a recipe by their IDs."""

    __tablename__ = "discount_recipes"

    discount_id: Mapped[int] = mapped_column(
        ForeignKey("discounts.id", ondelete="CASCADE"),
        primary_key=True,
    )
    recipe_id: Mapped[int] = mapped_column(Integer, primary_key=True)

    discount: Mapped["Discount"] = relationship(back_populates="items")

#