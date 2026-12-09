"""Discount and total calculations for orders."""

from decimal import ROUND_HALF_UP, Decimal

from .model import Order
from .schema import DiscountType, DiscountValidationResponse


def apply_discount(order: Order, discount: DiscountValidationResponse) -> None:
    """Apply a validated percentage or per-unit discount to an order."""
    eligible_ids = set(discount.eligible_recipe_ids)
    eligible_items = [
        item for item in order.items if item.recipes_id in eligible_ids
    ]
    eligible_subtotal = sum(
        (item.line_total for item in eligible_items),
        start=Decimal("0.00"),
    )

    if discount.discount_type == DiscountType.PERCENTAGE:
        savings = eligible_subtotal * discount.amount / Decimal("100")
    else:
        savings = sum(
            (
                min(
                    discount.amount * item.quantity,
                    item.line_total,
                )
                for item in eligible_items
            ),
            start=Decimal("0.00"),
        )

    order.discount_id = discount.id
    order.discount_amount = min(savings, eligible_subtotal).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )
    recalculate_totals(order)


def recalculate_totals(order: Order) -> None:
    """Recompute discounted subtotal, Quebec taxes, and order total."""
    order.subtotal = sum(
        (item.line_total for item in order.items),
        start=Decimal("0.00"),
    )

    taxable_subtotal = order.subtotal - order.discount_amount
    order.tax_gst = (taxable_subtotal * Decimal("0.05")).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )
    order.tax_qst = (taxable_subtotal * Decimal("0.09975")).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )
    order.total_amount=(
        taxable_subtotal
        + order.tax_gst
        + order.tax_qst
        + order.tip_amount
    )
