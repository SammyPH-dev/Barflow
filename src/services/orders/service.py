"""Business logic for order, order-item, pricing, and total calculations."""

from typing import Optional

from fastapi import HTTPException
from sqlalchemy import select

from .model import Order, OrderItem, OrderStatus, Order
from .schema import ApplyDiscountRequest, OrderCreate, OrderItemCreate, OrderStatusUpdate, OrderitemUpdate
from sqlalchemy.orm import Session
from decimal import ROUND_HALF_UP, Decimal

MOCK_RECIPES_PRICES: dict[int, Decimal] = {
    1: Decimal("10.00"),
    2: Decimal("12.50")
}

MOCK_DISCOUNTS = {
    "SAVE10": Decimal("0.10"),
    "SAVE15": Decimal("0.15")
}

def lookup_recipe_price(recipe_id: int) -> Optional[Decimal]:
    return MOCK_RECIPES_PRICES.get(recipe_id)

class OrderService():
    """Perform order and order-item operations using a SQLAlchemy session."""

    def __init__(self) -> None:
        pass

    # crud operations
    def create_order(self, db: Session, data: OrderCreate) -> Optional[Order]:
        """Create an order and its initial items, then calculate its totals.

        Recipe prices and promo-code rates currently come from module-level
        mock data. Invalid promo codes raise HTTP 400; unknown recipe IDs raise
        HTTP 404. The created order is returned, or ``None`` for missing data.
        """
        if data is None:
            return None

        promo_code = data.promo_code.strip().upper() if data.promo_code else None
        if data.promo_code is not None and (
            not promo_code or promo_code not in MOCK_DISCOUNTS
        ):
            raise HTTPException(status_code=400, detail="Invalid promo code")

        priced_items = []
        for item_data in data.items:
            unit_price = lookup_recipe_price(item_data.recipes_id)
            if unit_price is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Recipe {item_data.recipes_id} not found",
                )
            priced_items.append((item_data, unit_price))
        
        order = Order(
            bartender_id=None,
            table_number=data.table_number,
            status=OrderStatus.OPEN,
            subtotal=Decimal("0.00"),
            discount_amount=Decimal("0.00"),
            tax_gst=Decimal("0.00"),
            tax_qst=Decimal("0.00"),
            tip_amount=Decimal("0.00"),
            total_amount=Decimal("0.00"),
            notes=data.notes,
        )

        db.add(order)
        db.flush()

        for item_data, unit_price in priced_items:
            db.add(
                OrderItem(
                    order=order,
                    recipes_id=item_data.recipes_id,
                    quantity=item_data.quantity,
                    unit_price=unit_price,
                    line_total=unit_price * item_data.quantity,
                    special_instructions=item_data.special_instructions,
                )
            )

        self.recalculate_totals(db, order)
        if promo_code:
            self.apply_discount(
                db,
                order,
                ApplyDiscountRequest(promo_code=promo_code),
            )
        else:
            db.commit()
            db.refresh(order)

        return order

    def fetch_order(self, db: Session, id:int) -> Optional[Order]:
        """Fetch an order by primary key, or return ``None`` if absent."""
        return db.get(Order, id)
        

    def fetch_all_orders(self, db: Session) -> list[Order]:
        """Return all orders in ascending primary-key order."""
        stmt = select(Order).order_by(Order.id)
        return list(db.scalars(stmt).all())

    def update_order_status(
            self, db:Session, \
            order_id:int,
            data:OrderStatusUpdate, ) -> Optional[Order]:
                """Update an order's status and optional tip, then return it.

                Returns ``None`` when the order ID is not found.
                """
                order = db.get(Order, order_id)

                if order is None:
                    return None

                order.status=data.status

                if data.tip_amount is not None:
                    order.tip_amount = data.tip_amount
                    self.recalculate_totals(db, order)

                db.add(order)
                db.commit()
                db.refresh(order)

                return order

    def delete_order(self, db:Session, id:int) -> bool:
        """Delete an order and return whether the order existed."""
        order=db.get(Order, id)

        if order is None:
            return False

        db.delete(order)
        db.commit()
        return True

    def add_order_item(
        self,
        db:Session,
        order_id:int,
        items: list[OrderItemCreate],
    ) -> Optional[list[OrderItem]]:
        """Add one or more items to an existing order and recalculate totals.

        Returns ``None`` if the order or any requested recipe is not found.
        """
        
        order=db.get(Order, order_id)
        if order is None:
            return None

        created_items=[]

        for item_data in items:
            unit_price=lookup_recipe_price(item_data.recipes_id)
            if unit_price is None:
                return None

            item = OrderItem(
                order=order,
                recipes_id=item_data.recipes_id,
                quantity=item_data.quantity,
                unit_price=unit_price,
                line_total=unit_price*item_data.quantity,
                special_instructions=item_data.special_instructions
            )

            db.add(item)
            created_items.append(item)

        db.flush()
        self.recalculate_totals(db, order)
        db.commit()

        for item in created_items:
            db.refresh(item)

        return created_items

    def update_order_item(
            self,
            db:Session,
            order_item_id:int,
            data: OrderitemUpdate,
    ) -> Optional[OrderItem]:
        """Update an item's quantity or instructions and recalculate its order.

        Raises:
            HTTPException: If the order item does not exist.
        """
        item=db.get(OrderItem, order_item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Order item not found")

        if data.quantity is not None:
            item.quantity = data.quantity
            item.line_total = item.unit_price * data.quantity

        if data.special_instructions is not None:
            item.special_instructions = data.special_instructions

        db.flush()
        self.recalculate_totals(db, item.order)
        db.commit()
        db.refresh(item)
        return item

    def remove_order_item(self, db:Session, order_item:OrderItem)->bool:
        """Remove an item, recalculate its order totals, and return success."""
        order=order_item.order
        order.items.remove(order_item)
        self.recalculate_totals(db, order)
        db.commit()
        return True


    # item operations
    def apply_discount(
            self,
            db:Session,
            order:Order,
            discount:ApplyDiscountRequest,
    ) -> bool:
        """Apply a known promo-code rate to an order and update its total.

        Returns ``False`` if the promo code is not in the service's mock data.
        """

        rate= MOCK_DISCOUNTS.get(discount.promo_code.strip().upper())
        
        if rate is None:
            return False

        order.discount_amount = (order.subtotal * rate).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        self.recalculate_totals(db, order)
        db.commit()
        db.refresh(order)
        return True
        

    def recalculate_totals(self, db:Session, order:Order):
        """Recompute the order subtotal and total from its current items."""
        order.subtotal = sum(
            (item.line_total for item in order.items),
            start=Decimal("0.00"),
        )

        order.total_amount=(
            order.subtotal
            - order.discount_amount
            + order.tax_gst
            + order.tax_qst
            + order.tip_amount
        )





    

    