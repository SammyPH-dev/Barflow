"""SQLAlchemy models for orders and their associated line items."""

from .base import Base

from enum import StrEnum
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

#test
#defines how data is stored in your MariaDB database (SQLAlchemy ORM tables)

class OrderStatus(StrEnum):
    """Lifecycle states supported for an order.

    OPEN orders can receive items; IN_PROGRESS orders have started preparation.
    COMPLETED and CANCELLED are terminal states.
    """
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"

class Order(Base):
    """Persist an order, its financial totals, and its related items.

    Attributes:
        table_number: Optional table or service location associated with the order.
        bartender_id: ID of the bartender who created the order.
        discount_id: ID of the discount applied to the order, if any.
        subtotal: Sum of all item line totals before discounts and tax.
        discount_amount: Amount subtracted from the subtotal.
        tax_gst: Goods and Services Tax charged on the discounted subtotal.
        tax_qst: Quebec Sales Tax charged on the discounted subtotal.
        tip_amount: Tip included in the final total.
        total_amount: Discounted subtotal plus tax and tip.
        items: Line items belonging to this order.
    """

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    table_number: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        index=True
    )
    

    #Foreign keys linking to sibling domain tables
    bartender_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        index=True,
    )

    discount_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        index=True,
    )

    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus, name="order_status_enum"),
        default=OrderStatus.OPEN,
        nullable=False,
        index=True
    )

    #monetary field stored with exact decimal precision for Mariadb
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(10,2),
        default=Decimal("0.00"),
        nullable=False
    )
    
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(10,2),
        default=Decimal("0.00"),
        nullable=False
    )
    
    tax_gst: Mapped[Decimal] = mapped_column(
        Numeric(10,2),
        default=Decimal("0.00"),
        nullable=False
    )

    tax_qst: Mapped[Decimal] = mapped_column(
        Numeric(10,2), 
        default=Decimal("0.00"), 
        nullable=False
    )

    tip_amount: Mapped[Decimal] = mapped_column(
        Numeric(10,2), 
        default=Decimal("0.00"), 
        nullable=False
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(10,2), 
        default=Decimal("0.00"), 
        nullable=False
    )

    notes: Mapped[Optional[str]] = mapped_column(
        String(255), 
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(), 
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(), 
        onupdate=func.now(), 
        nullable=False,
    )

    #Relationships
    items: Mapped[List[OrderItem]] = relationship(
        "OrderItem",
        back_populates = "order",
        foreign_keys="OrderItem.order_id",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    

class OrderItem(Base):
    """Persist one recipe line item and its price snapshot on an order.

    Attributes:
        order_id: ID of the parent order.
        recipes_id: ID of the recipe in the separate recipe service.
        quantity: Number of units ordered.
        unit_price: Price per unit captured when the item is added.
        line_total: Unit price multiplied by quantity.
        special_instructions: Optional preparation notes for this item.
        order: Parent order containing this line item.
    """

    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False, index=True
    )

    recipes_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False, index=True
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(10,2),
        nullable=False
    )

    line_total: Mapped[Decimal] = mapped_column(
        Numeric(10,2),
        nullable=False
    )

    special_instructions: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )



    #Relationship
    order: Mapped[Order] = relationship(
        "Order", 
        back_populates="items",
        foreign_keys=[order_id],
    )




