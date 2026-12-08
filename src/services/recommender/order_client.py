import httpx
from src.services.recommender.schemas import OrderResponse

async def get_all_orders(
        gateway_url: str,
        authorization: str,

) -> list[OrderResponse]:
    async with httpx.AsyncClient(
        base_url=gateway_url,
        timeout=10,
    ) as client:
        response = await client.get(
            "api/v1/orders/",
            headers={"Authorization": authorization},
        )
        response.raise_for_status()

    return [
        OrderResponse.model_validate(order)
        for order in response.json()
    ]