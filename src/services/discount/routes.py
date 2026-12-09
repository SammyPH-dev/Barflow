"""HTTP routes for creating and managing discounts."""

# Author: Jason

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .database_connector import get_db
from .schema import (
    DiscountBestRequest,
    DiscountCreate,
    DiscountResponse,
    DiscountUpdate,
    DiscountValidateRequest,
    DiscountValidateResponse,
)
from .service import DiscountService


router = APIRouter(prefix="/api/v1/discounts", tags=["discount"])
discount_service=DiscountService()

# CREATE
@router.post(
    "/",
    response_model=DiscountResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_discount(data:DiscountCreate, db:Session = Depends(get_db)):
    """Create a discount and return it with HTTP 201.

    Args:
        data: Validated promo code, discount rate, and active state.
        db: Database session provided by FastAPI.

    Raises:
        HTTPException: If discount data is missing.
    """
    discount = discount_service.create_discount(db, data)
    if discount is None:
        raise HTTPException(status_code=400, detail="Discount Data is required")
    return discount

# READ
@router.get("/{discount_id}", response_model=DiscountResponse)
async def read_discount(discount_id: int, db:Session = Depends(get_db)):
    """Return one discount by ID, or raise HTTP 404 if it does not exist."""
    discount=discount_service.fetch_discount(db, discount_id)
    if discount is None:
        raise HTTPException(status_code=404, detail="Discount not found")
    return discount

# READ ALL
@router.get("/", response_model=list[DiscountResponse])
async def read_all_discounts(db:Session = Depends(get_db)):
    """Return all discounts ordered by their database ID."""
    return discount_service.fetch_all_discounts(db)

# UPDATE
@router.put("/{discount_id}", response_model=DiscountResponse)
async def update_discount(discount_id: int, data:DiscountUpdate, db:Session = Depends(get_db)):
    """Update the supplied fields of a discount, or raise HTTP 404 if absent."""
    discount = discount_service.update_discount(db, discount_id, data)
    if discount is None:
        raise HTTPException(status_code=404, detail="Discount not found")
    return discount

# DELETE
@router.delete("/{discount_id}", response_model=bool)
async def delete_discount(discount_id: int, db:Session=Depends(get_db)):
    """Delete a discount by ID and return whether the deletion succeeded."""
    deleted = discount_service.delete_discount(db, discount_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Discount not found")
    return deleted

# Validate
@router.post("/validate", response_model=DiscountValidateResponse)
async def validate_discount(
    data: DiscountValidateRequest,
    db:Session = Depends(get_db),
    ) -> DiscountValidateResponse:
    """Validate a promo code against the requested recipes."""
    discount=discount_service.validate_discount(db, data)

    if discount is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Promo code is invalid, inactive, expired, or not applicable "
                "to the requested recipes."
            ),
        )
    return discount


@router.post("/best", response_model=DiscountValidateResponse | None)
async def find_best_discount(
    data: DiscountBestRequest,
    db: Session = Depends(get_db),
) -> DiscountValidateResponse | None:
    """Return the active discount that yields the greatest order savings."""
    return discount_service.find_best_discount(db, data)
    