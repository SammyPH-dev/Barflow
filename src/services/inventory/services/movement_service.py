"""
Movement Service Module

Every change to the quantity of a lot goes through record_movement().
It applies the change to the lot and saves the StockMovement to keep a trace of it,
the same way for every type: (RESTOCK, DEDUCTION, RETURN).

Each kind of change keeps its own route and service (different roles, data and rules),
only this last step is shared.

Author: Zacchary Bedard-Chenier
Date: 21/11/2026
Version: 1.0
"""

from ..models import StockMovement
from .errors import InvalidOperationError


def record_movement(session, lot, change, movement_type, user_id=None,
                    order_id=None, button_press_id=None):
    """Applies a +/- change to a lot and save the movement. Does not commit.

    The caller must have locked the lot (with_for_update) if other requests can change it.

    Args:
        session: The database session of the request.
        lot (LotStock): The lot to change.
        change (Decimal): Negative = the stock goes down
                          positive = the stock goes up.
        movement_type (MovementType): Why the quantity changes.
        user_id (int, optional): The id of the user making the change.
        order_id (int, optional): The id of the client order (DEDUCTION and RETURN only).
        button_press_id (str, optional): Id of the + or - press on the POS (DEDUCTION and RETURN only).

    Returns:
        The new StockMovement.

    Raises:
        InvalidOperationError: If the lot would hold a negative quantity.
    """
    # the quantity of a lot can never become negative
    if lot._quantity + change < 0:
        raise InvalidOperationError(
            f'Lot with id "{lot._id}" holds {lot._quantity}, it cannot be changed by {change}.'
        )

    lot._quantity += change

    movement = StockMovement(
        _lot_stock_id=lot._id,
        _type=movement_type,
        _quantity_change=change,
        _order_id=order_id,
        _button_press_id=button_press_id,
        _user_id=user_id
    )
    session.add(movement)

    return movement
