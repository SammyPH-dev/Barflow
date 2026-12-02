import httpx

from .schemas import InventoryIngredient


def get_inventory_ingredients(
    gateway_url: str,
    authorization: str,
) -> list[InventoryIngredient]:
    """Retrieve inventory ingredients through the gateway."""

    # Open an HTTP client and close it when the request is finished.
    with httpx.Client(
        base_url=gateway_url,
        timeout=10,
    ) as client:
        response = client.get(
            "/api/v1/inventory/ingredients",
            headers={"Authorization": authorization},
        )

        # Stop if the gateway or inventory returns an error.
        response.raise_for_status()

        # Read the JSON response.
        data = response.json()

        # Validate each ingredient using our schema.
        return [
            InventoryIngredient.model_validate(ingredient)
            for ingredient in data["ingredients"]
        ]