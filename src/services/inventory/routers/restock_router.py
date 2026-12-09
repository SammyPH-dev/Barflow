"""
Restock Routes Module

This module implements the REST endpoints for the supplier orders (orders to refill the inventory).
For now, a supplier order is received immediately when it is placed.
Manager only.

Author: Zacchary Bedard-Chenier
Date: 20/11/2026
Version: 1.0
"""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from ..database_connection import get_session
from ..permissions import manager_required
from ..schemas.supplier_order import SupplierOrderDbSchema
from ..services import supplier_order_service
from .router_utils import error_response, money_json, quantity_json, unit_price_json

router = APIRouter(tags=['restock'])


def lines_json(order):
    # each line of the order, with the lot it created (one lot per line)
    return [
        {
            'id': line._id,
            'ingredient_id': line._ingredient_id,
            'lot_stock_id': line._lot_stock_id,
            'quantity': quantity_json(line._quantity),
            'unit_price': unit_price_json(line._unit_price)
        }
        for line in order._lines
    ]


def supplier_order_json(order):
    return {
        'id': order._id,
        'placed_by': order._placed_by,
        'order_date': order._order_date.isoformat(),
        'status': order._status.value,
        'total': money_json(order._total),
        'lines': lines_json(order)
    }


# create_supplier_order()
@router.post('/supplier-orders')
def create_supplier_order(data: SupplierOrderDbSchema,
                          session: Session = Depends(get_session),
                          manager: dict = Depends(manager_required)):
    """Place a supplier order. It is received immediately: one lot is added to the inventory
    for each line, so the stock goes up right away.

    The expiry date of each lot is calculated from the shelf life of its ingredient
    (ex: an ingredient that lasts 7 days expires 7 days after the order day).

    Args:
        None. The order is obtained from the JSON request body containing:
            - lines (list, at least one, no maximum): Each ingredient_id (int) and
              packages (int > 0, number of packages ordered).
        The quantity of each lot (packages x package_size) and the prices come from the ingredient,
        never from the client. The unit_price of each line is the price of 1 ml / g / unit (6 decimals).
        The Manager placing the order is taken from the request, not from the body.

    Returns:
        A JSON object containing the created order (status RECEIVED) with its lines
        and the lot of each line, and HTTP 201 (Created).
        On error: nothing is saved and a JSON error message with the appropriate HTTP status code
        (403 not a Manager, 404 unknown ingredient, 422 invalid data, 500 server error).
    """
    try:
        order = supplier_order_service.create_order(session, data, manager_id=manager['id'])
        session.commit()

        return JSONResponse(supplier_order_json(order), status_code=201)
    except Exception as e:
        return error_response(session, e, 'creating the supplier order')

