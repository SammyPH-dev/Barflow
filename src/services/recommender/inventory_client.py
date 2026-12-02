import httpx
from .schemas import Stock
"""
Inventory client to run the service as a server

The module calls the inventory service's  /stock endpoint by making it run on its own server. This module run the server
in order to be capable of calling the inventory service without making it a monolithic app.
"""
async def get_inventory_stock(
    gateway_url: str,
    authorization: str,
) -> list[Stock]:
    """Retrieve usable stock through the gateway using the caller's token."""

    async with httpx.AsyncClient(
        base_url=gateway_url,
        timeout=10,
    ) as client:
        response = await client.get(
            "/api/v1/inventory/stock",
            headers={"Authorization": authorization},
        )

        response.raise_for_status()

        data = response.json()

        return [
            Stock.model_validate(item)
            for item in data["stock"]
        ]


