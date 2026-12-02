from fastapi import APIRouter, Depends
from .service import get_recommendations, get_expiring_stocks, get_recipes_containing, get_expiring_recipe_recommendations
from .schemas import StatusResponse, Recommendations, Stock, Recipe, ExpiringDrink
from .dependencies import get_authorization


router = APIRouter(
    prefix="/api/v1/recommendations",
)

@router.get("/", response_model=StatusResponse)
async def root() -> StatusResponse:
    return StatusResponse(message="API is online")

@router.get("/drinks", response_model=Recommendations)
async def recommendations(
    authorization: str = Depends(get_authorization),
) -> Recommendations:
    """Receive the caller's token and request both recommendation lists."""

    return await get_recommendations(
        authorization=authorization,
    )


@router.get("/expiring_stocks", response_model=list[Stock])
async def expiring_stocks(
    authorization: str = Depends(get_authorization),
) -> list[Stock]:
    """Return expiring stock using the caller's authorization."""

    return await get_expiring_stocks(
        authorization=authorization,
    )

@router.get("/expiring_recipes", response_model=list[ExpiringDrink])
async def expiring_recipes(
    authorization: str = Depends(get_authorization),
) -> list[ExpiringDrink]:
    """Request expiring-drink recommendations using the caller's token."""

    return await get_expiring_recipe_recommendations(
        authorization=authorization,
    )