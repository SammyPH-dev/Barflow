import httpx

from .schemas import Recipe


async def get_recipes_by_ids(
    gateway_url: str,
    authorization: str,
    recipe_ids: list[int],
) -> list[Recipe]:
    """Retrieve selected recipes through the API gateway."""

    # An empty selection should not request the entire recipe catalog.
    if not recipe_ids:
        return []

    # Repeat the query parameter for each requested ID.
    params = [
        ("recipe_ids", recipe_id)
        for recipe_id in recipe_ids
    ]

    async with httpx.AsyncClient(
        base_url=gateway_url,
        timeout=10,
    ) as client:
        response = await client.get(
            "/api/v1/recipes",
            params=params,
            headers={"Authorization": authorization},
        )

        response.raise_for_status()

        return [
            Recipe.model_validate(recipe)
            for recipe in response.json()
        ]

async def get_recipes_containing(
    gateway_url: str,
    authorization: str,
    ingredient_ids: list[int],
) -> list[Recipe]:
    """Retrieve recipes containing at least one requested ingredient."""

    # No ingredient IDs means there are no matching recipes to request.
    if not ingredient_ids:
        return []

    params = [
        ("ingredient_ids", ingredient_id)
        for ingredient_id in ingredient_ids
    ]

    async with httpx.AsyncClient(
        base_url=gateway_url,
        timeout=10,
    ) as client:
        response = await client.get(
            "/api/v1/recipes",
            params=params,
            headers={"Authorization": authorization},
        )

        response.raise_for_status()

        return [
            Recipe.model_validate(recipe)
            for recipe in response.json()
        ]

async def get_all_recipes(
    gateway_url: str,
    authorization: str,
) -> list[Recipe]:
    async with httpx.AsyncClient(
        base_url=gateway_url,
        timeout=10,
    ) as client:
        response = await client.get(
            "/api/v1/recipes",
            params={},
            headers={"Authorization": authorization},
        )
        response.raise_for_status()

        return [
            Recipe.model_validate(recipe)
            for recipe in response.json()
        ]