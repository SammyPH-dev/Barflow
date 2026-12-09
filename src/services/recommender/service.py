from datetime import date, timedelta
from logging import raiseExceptions
import os
from . import recipe_client
from .schemas import (Recommendations, ExpiringDrink, PopularDrink, RecipeSalesCount)
from src.services.recommender.inventory_client import get_inventory_stock
from src.services.recommender.order_client import get_all_orders
from .schemas import Stock, Recipe

async def get_recipe_sales_counts(Authorization: str) -> list[RecipeSalesCount]:
    """Return all recipes sales counts."""
    orders = await get_all_orders(
        gateway_url=os.getenv("GATEWAY_URL", "http://localhost:8000"),
        authorization=Authorization,
    )

    sales_counts: dict[int, int] = {}
    for order in orders:
        if order.status == "CANCELLED":
            continue
        for item in order.items:
            sales_counts[item.recipes_id] = sales_counts.get(item.recipes_id, 0) + item.quantity

    return [
        RecipeSalesCount(
            recipe_id = recipe_id,
            quantity_ordered = quantity_ordered,
        )
        for recipe_id, quantity_ordered in sales_counts.items()
    ]


async def get_recommendations(
    authorization: str,
) -> Recommendations:
    """Calculate both lists using one inventory response."""

    stocks = await get_inventory_stock(
        gateway_url=os.getenv("GATEWAY_URL", "http://localhost:8000"),
        authorization=authorization,
    )

    expiring_drinks = await get_expiring_recipe_recommendations(
        stocks,
        authorization=authorization,
        cutoff=7,
    )

    popular_drinks = await get_popular_drink_recommendations(
        stocks,
        authorization=authorization,
    )

    return Recommendations(
        expiring_drinks=expiring_drinks,
        popular_drinks=popular_drinks,
    )

async def get_stocks(
    authorization: str,
    cutoff: int | None = None,
) -> list[Stock]:
    """Retrieve stock through the gateway and filter approaching expiry."""

    stocks = await get_inventory_stock(
        gateway_url=os.getenv("GATEWAY_URL", "http://localhost:8000"),
        authorization=authorization,
    )

    return _filter_expiring_stocks(stocks, cutoff)

# Helper method to filter
def _filter_expiring_stocks(
    stocks: list[Stock],
    cutoff: int | None = None,
) -> list[Stock]:
    """
    Helper function to filter expiring stocks by the cutoff days
    (If the cutoff is 7 for example, it would return all expiring stocks that is expiring in 7 days and under)
    """
    if cutoff is None:
        return stocks

    today = date.today()
    cutoff_date = today + timedelta(days=cutoff)
    expiring_stocks: list[Stock] = []

    for stock in stocks:
        # The schema already converted these fields into Python types.
        if stock.next_expiry is None or stock.usable_quantity <= 0:
            continue

        if today <= stock.next_expiry <= cutoff_date:
            expiring_stocks.append(stock)

    return expiring_stocks


def _has_enough_stock(
    recipe: Recipe,
    stocks: list[Stock],
) -> bool:
    """Check whether usable stock can make one serving of a recipe."""

    if not recipe.ingredient_ids:
        return False

    for ingredient in recipe.ingredient_ids:
        found = False

        for stock in stocks:
            if stock.ingredient_id == ingredient.ingredient_id:
                found = True

                # Quantities must use the same unit before comparison.
                if stock.mesure_unit != ingredient.unit:
                    return False

                if stock.usable_quantity < ingredient.quantity:
                    return False

                # This ingredient has enough stock.
                # Stop searching inventory and check the next ingredient.
                break

        # No inventory entry matched this ingredient.
        if not found:
            return False

    return True

def get_available_recipes(
    expiring_recipes: list[Recipe],
    stocks: list[Stock],
) -> list[Recipe]:
    """Keep only recipes with enough stock for one serving or more."""

    available_recipes: list[Recipe] = []

    for recipe in expiring_recipes:
        # Check every ingredient required by this recipe.
        if _has_enough_stock(recipe, stocks):
            available_recipes.append(recipe)

    return available_recipes

async def get_all_recipes(authorization: str) -> list[Recipe]:
    """Get all recipes."""
    recipes = await recipe_client.get_all_recipes(
        gateway_url=os.getenv("GATEWAY_URL", "http://localhost:8000"),
        authorization=authorization)
    return recipes

async def get_expiring_recipe_recommendations(
    stocks: list[Stock] | None = None,
    *,
    authorization: str,
    cutoff: int | None = None,
) -> list[ExpiringDrink]:
    """Find available recipes using ingredients approaching expiry."""

    # Fetch inventory only when the caller hasn't provided it.
    if stocks is None:
        stocks = await get_inventory_stock(
            gateway_url=os.getenv("GATEWAY_URL", "http://localhost:8000"),
            authorization=authorization,
        )

    # Identify ingredients approaching expiry.
    expiring_stocks = _filter_expiring_stocks(stocks, cutoff)

    ingredient_ids = [
        stock.ingredient_id
        for stock in expiring_stocks
    ]

    # Find  recipes containing those ingredients.
    matching_recipes = await recipe_client.get_recipes_containing(
        gateway_url=os.getenv("GATEWAY_URL", "http://localhost:8000"),
        authorization=authorization,
        ingredient_ids=ingredient_ids,
    )

    # Keep recipes that have enough ingredients.
    available_recipes = get_available_recipes(
        matching_recipes, stocks
    )

    # Determine the date used to order each recipe.
    def expiry_sort_key(recipe: Recipe) -> date:
        expiry = _get_recipe_expiry(recipe, stocks)

        # Recipes without an expiry date would go last.
        return expiry if expiry is not None else date.max

    # Order the available recipes by their earliest ingredient expiry.
    sorted_recipes = sorted(available_recipes, key=expiry_sort_key)

    # Convert each recipe into a recommendation with an explanation.
    recommendations: list[ExpiringDrink] = []

    for recipe in sorted_recipes:
        recommendation = _build_expiring_drink(recipe, stocks)
        recommendations.append(recommendation)

    return recommendations

def _get_recipe_expiry(
    recipe: Recipe,
    stocks: list[Stock],
) -> date | None:
    """Find the earliest ingredient expiry for a recipe."""

    earliest_expiry: date | None = None

    for ingredient in recipe.ingredient_ids:
        for stock in stocks:
            if stock.ingredient_id == ingredient.ingredient_id:
                # Ignore ingredients without a dated expiry.
                if stock.next_expiry is not None:
                    if earliest_expiry is None or stock.next_expiry < earliest_expiry:
                        earliest_expiry = stock.next_expiry

                    break

    return earliest_expiry

def _build_expiring_drink(
    recipe: Recipe,
    stocks: list[Stock],
) -> ExpiringDrink:
    """Turn an expiring recipe into a recommendation with an explanation."""

    expiry = _get_recipe_expiry(recipe, stocks)

    # This helper should only receive recipes with a known expiry.
    if expiry is None:
        raise ValueError(f"Recipe {recipe.recipe_id} has no ingredient expiry date.")

    days_remaining = (expiry - date.today()).days

    if days_remaining == 0:
        reason = "One of the ingredients is expiring today."
    elif days_remaining == 1:
        reason = "One of the ingredients is expiring tomorrow."
    else:
        reason = f"One of the ingredients is expiring in {days_remaining} days."

    return ExpiringDrink(
        recipe_id=recipe.recipe_id,
        name=recipe.name,
        reason=reason,
        image_url=recipe.image_url,
        base_price=recipe.base_price,
    )

async def get_popular_drink_recommendations(
    stocks: list[Stock] | None = None,
    *,
    authorization: str,
) -> list[PopularDrink]:
    """Rank available drinks by servings sold, highest first."""

    sales_counts = await get_recipe_sales_counts(authorization)

    recipe_ids = [
        sales.recipe_id
        for sales in sales_counts
    ]
    recipes = await recipe_client.get_recipes_by_ids(
        gateway_url=os.getenv("GATEWAY_URL", "http://localhost:8000"),
        authorization=authorization,
        recipe_ids=recipe_ids,
    )

    # Use all usable inventory to check recipe availability.
    if stocks is None:
        stocks = await get_inventory_stock(
            gateway_url=os.getenv("GATEWAY_URL", "http://localhost:8000"),
            authorization=authorization,
        )

    recommendations: list[PopularDrink] = []

    for recipe in recipes:
        # Skip recipes that cannot currently be prepared.
        if not _has_enough_stock(recipe, stocks):
            continue

        for sales in sales_counts:
            if sales.recipe_id == recipe.recipe_id:
                # A recipe with no sales isn't a popular recommendation.
                if sales.quantity_ordered > 0:
                    recommendations.append(
                        PopularDrink(
                            recipe_id=recipe.recipe_id,
                            name=recipe.name,
                            quantity_ordered=sales.quantity_ordered,
                            image_url=recipe.image_url,
                            base_price=recipe.base_price,
                        )
                    )

                break

    # Give sorted() the sales quantity to compare for each drink.
    def sales_sort_key(drink: PopularDrink) -> int:
        return drink.quantity_ordered or 0

    ranked_drinks = sorted(
        recommendations,
        key=sales_sort_key,
        reverse=True,
    )

    return ranked_drinks[:10]