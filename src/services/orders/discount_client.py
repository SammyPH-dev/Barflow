"""Discount service lookups through the gateway."""

import os
from typing import Optional

import httpx
from fastapi import HTTPException, status

from .model import OrderItem
from .schema import DiscountValidationResponse


def lookup_discount(
        promo_code: str,
        recipe_ids: list[int],
        authorization: str,
    ) -> DiscountValidationResponse:
    """Validate a promo code and its recipe eligibility through the gateway.

    Args:
        promo_code: Code to validate.
        recipe_ids: Recipe IDs that the order discount should cover.
        authorization: Authorization header forwarded to the gateway.

    Returns:
        The validated discount and the recipe IDs eligible for it.

    Raises:
        HTTPException: If the gateway is unavailable, rejects the request, or
            returns an invalid response.
    """
    gateway_url = os.getenv("GATEWAY_URL")

    if not gateway_url:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Discount service unavailable",
        )

    try:
        response = httpx.post(
            f"{gateway_url}/api/v1/discounts/validate",
            json={"promo_code": promo_code, "recipe_ids": recipe_ids},
            headers={"Authorization":authorization},
            timeout=10,
        )
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Discount service unavailable"
        )

    if response.status_code == 400:
        raise HTTPException(400, detail=response.json().get("detail", "Invalid promo code"))
    if response.status_code in (401, 403):
        raise HTTPException(response.status_code, detail="Discount access denied")
    if response.status_code >= 400:
        raise HTTPException(502, detail="Unable to validate promo code")

    try:
        return DiscountValidationResponse.model_validate(response.json())
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Discount service returned an invalid response"
        ) from error


def lookup_best_discount(
        items: list[OrderItem],
        authorization: str,
) -> Optional[DiscountValidationResponse]:
    """Find the best discount eligible for the supplied order items.

    Args:
        items: Order lines to evaluate.
        authorization: Authorization header forwarded to the gateway.

    Returns:
        The best validated discount, or ``None`` if there are no items or no
        applicable discount.

    Raises:
        HTTPException: If the gateway is unavailable, rejects the request, or
            returns an invalid response.
    """
    if not items:
        return None

    gateway_url = os.getenv("GATEWAY_URL")
    if not gateway_url:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Discount service unavailable",
        )

    try:
        response = httpx.post(
            f"{gateway_url}/api/v1/discounts/best",
            json={
                "items": [
                    {
                        "recipe_id": item.recipes_id,
                        "quantity": item.quantity,
                        "line_total": str(item.line_total),
                    }
                    for item in items
                ],
            },
            headers={"Authorization": authorization},
            timeout=10,
        )
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Discount service unavailable",
        ) from error

    if response.status_code in (401, 403):
        raise HTTPException(response.status_code, detail="Discount access denied")
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail="Unable to find an applicable discount")

    try:
        payload = response.json()
        return (
            None
            if payload is None
            else DiscountValidationResponse.model_validate(payload)
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Discount service returned an invalid response",
        ) from error
