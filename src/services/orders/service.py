"""Business logic for order, order-item, pricing, and total calculations."""

from decimal import Decimal
from typing import Optional

from fastapi import Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .discount_client import lookup_best_discount, lookup_discount
from .model import Order, OrderItem, OrderStatus
from .pricing import apply_discount, recalculate_totals
from .recipe_client import lookup_recipe_price, lookup_recipe_prices

from .schema import (
    OrderCreate,
    OrderItemCreate,
    OrderStatusUpdate,
    OrderitemUpdate,
)


class OrderService():
    """Perform order and order-item operations using a SQLAlchemy session."""

    def __init__(self) -> None:
        """Initialize a stateless order service."""
        pass

    # crud operations
    def create_order(
        self,
        db: Session,
        data: OrderCreate,
        authorization: str = Header(...),
        *,
        bartender_id: int,
    ) -> Optional[Order]:
        """Create an order and its initial items, then calculate its totals.

        Recipe prices and promo-code validation are retrieved from their
        respective services. The created order is returned, or ``None`` for
        missing data.
        """
        if data is None:
            return None

        recipe_ids = list(dict.fromkeys(
            item_data.recipes_id
            for item_data in data.items
        ))
        recipe_prices = lookup_recipe_prices(recipe_ids, authorization)

        priced_items = []
        for item_data in data.items:
            unit_price = recipe_prices.get(item_data.recipes_id)
            if unit_price is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Recipe {item_data.recipes_id} not found",
                )
            priced_items.append((item_data, unit_price))

        promo_code = (
            data.promo_code.strip().upper()
            if data.promo_code is not None
            else None
        )
        if data.promo_code is not None and not promo_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Promo code cannot be blank",
            )
        discount=None
        order = Order(
            bartender_id=bartender_id,
            table_number=data.table_number,
            status=OrderStatus.IN_PROGRESS if data.items else OrderStatus.OPEN,
            subtotal=Decimal("0.00"),
            discount_amount=Decimal("0.00"),
            tax_gst=Decimal("0.00"),
            tax_qst=Decimal("0.00"),
            tip_amount=Decimal("0.00"),
            total_amount=Decimal("0.00"),
            notes=data.notes,
        )
        if promo_code:
            recipe_ids = list(dict.fromkeys(item.recipes_id for item in data.items))
            if not recipe_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Add an item before applying a promo code"
                )
            discount = lookup_discount(promo_code, recipe_ids, authorization)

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

        recalculate_totals(order)
        if discount is not None:
            apply_discount(order, discount)
        elif order.items:
            self.apply_best_discount(order, authorization)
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
                recalculate_totals(order)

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
        authorization: str = Header(...)
    ) -> Optional[list[OrderItem]]:
        """Add one or more items to an existing order and recalculate totals.

        Returns ``None`` if the order or any requested recipe is not found.
        """
        
        order=db.get(Order, order_id)
        if order is None:
            return None

        created_items=[]

        for item_data in items:
            unit_price=lookup_recipe_price(item_data.recipes_id, authorization)
            if unit_price is None:
                return None

            item = OrderItem(
                order_id=order.id,
                recipes_id=item_data.recipes_id,
                quantity=item_data.quantity,
                unit_price=unit_price,
                line_total=unit_price*item_data.quantity,
                special_instructions=item_data.special_instructions
            )

            order.items.append(item)
            db.add(item)
            created_items.append(item)

        if order.status == OrderStatus.OPEN:
            order.status = OrderStatus.IN_PROGRESS
        db.flush()
        self.apply_best_discount(order, authorization)
        db.commit()

        for item in created_items:
            db.refresh(item)

        return created_items

    def update_order_item(
            self,
            db:Session,
            order_item_id:int,
            data: OrderitemUpdate,
            authorization: str,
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

        if item.order.status == OrderStatus.OPEN:
            item.order.status = OrderStatus.IN_PROGRESS

        db.flush()
        self.apply_best_discount(item.order, authorization)
        db.commit()
        db.refresh(item)
        return item

    def remove_order_item(
            self,
            db: Session,
            order_item: OrderItem,
            authorization: str,
    ) -> bool:
        """Remove an item, recalculate its order totals, and return success."""
        order=order_item.order
        order.items.remove(order_item)
        db.flush()
        self.apply_best_discount(order, authorization)
        db.commit()
        return True


    # item operations
    def apply_best_discount(
            self,
            order: Order,
            authorization: str,
    ) -> None:
        """Refresh an order's single automatic discount and totals."""
        discount = lookup_best_discount(order.items, authorization)
        if discount is None:
            order.discount_id = None
            order.discount_amount = Decimal("0.00")
            recalculate_totals(order)
            return

        apply_discount(order, discount)





    

    