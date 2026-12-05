from fastapi import APIRouter, Depends
from .service import (get_recommendations, get_stocks,
                      get_expiring_recipe_recommendations,
                      get_available_recipes, get_all_recipes
                      )
from .schemas import StatusResponse, Recommendations, Stock, Recipe, ExpiringDrink, AvailableRecipe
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

@router.get("/available", response_model=list[AvailableRecipe])
async def list_available_recipes(
authorization: str = Depends(get_authorization),
) -> list[AvailableRecipe]:
    """Return available recipes AND non-available recipes with a flag distinguish them"""
    all_recipes = await get_all_recipes(authorization=authorization)
    stocks = await get_stocks(authorization=authorization)
    available_recipes = get_available_recipes(all_recipes, stocks)

    available_ids = {
        recipe.recipe_id
        for recipe in available_recipes
    }

    completed_list_recipes = [
        AvailableRecipe(
            **recipe.model_dump(),
            is_available=recipe.recipe_id in available_ids,
        )
        for recipe in all_recipes
    ]

    return completed_list_recipes


@router.get("/expiring_stocks", response_model=list[Stock])
async def expiring_stocks(
    authorization: str = Depends(get_authorization),
) -> list[Stock]:
    """Return expiring stock using the caller's authorization."""

    return await get_stocks(
        authorization=authorization,
        cutoff=7
    )

@router.get("/expiring_recipes", response_model=list[ExpiringDrink])
async def expiring_recipes(
    authorization: str = Depends(get_authorization),
) -> list[ExpiringDrink]:
    """Request expiring-drink recommendations using the caller's token."""

    return await get_expiring_recipe_recommendations(
        authorization=authorization,
        cutoff=7
    )