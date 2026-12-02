from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from services.discount.database_connector import get_db
from services.discount.schema import DiscountCreate, DiscountResponse, DiscountUpdate
from services.discount.service import DiscountService


router = APIRouter(prefix="/api/v1/discounts", tags=["discount"])
discount_service=DiscountService()

# CREATE
@router.post(
    "/",
    response_model=DiscountResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_discount(data:DiscountCreate, db:Session = Depends(get_db)):
    discount = discount_service.create_discount(db, data)
    if discount is None:
        raise HTTPException(status_code=400, detail="Discount Data is required")
    return discount

# READ
@router.get("/{discount_id}", response_model=DiscountResponse)
async def read_discount(discount_id: int, db:Session = Depends(get_db)):
    discount=discount_service.fetch_discount(db, discount_id)
    if discount is None:
        raise HTTPException(status_code=404, detail="Discount not found")
    return discount

# READ ALL
@router.get("/", response_model=list[DiscountResponse])
async def read_all_discounts(db:Session = Depends(get_db)):
    return discount_service.fetch_all_discounts(db)

# UPDATE
@router.put("/{discount_id}", response_model=DiscountResponse)
async def update_discount(discount_id: int, data:DiscountUpdate, db:Session = Depends(get_db)):
    discount = discount_service.update_discount(db, discount_id, data)
    if discount is None:
        raise HTTPException(status_code=404, detail="Discount not found")
    return discount

# DELETE
@router.delete("/{discount_id}", response_model=bool)
async def delete_discount(discount_id: int, db:Session=Depends(get_db)):
    deleted = discount_service.delete_discount(db, discount_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Discount not found")
    return deleted

#