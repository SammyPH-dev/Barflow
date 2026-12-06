import { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../services/api";
import type { RecommendationsResponse, AllDrink } from "./types";
import type {
  OrderDetails,
  OrderItemSummary,
  OrderSummary,
} from "../services/orderTypes";

// Request both recommendation lists from the backend, through the API Gateway.
// Throws an ApiError (with the server's message) if the request fails.
export async function getRecommendations(accessToken: string): Promise<RecommendationsResponse> {
  return apiRequest<RecommendationsResponse>("/api/v1/recommendations/drinks", accessToken);
}

export function createOrder(accessToken: string, tableNumber: string) {
  return apiRequest<OrderSummary>("/api/v1/orders/", accessToken, {
    method: "POST",
    body: JSON.stringify({ table_number: tableNumber, items: [] }),
  });
}

export function completeOrder(
  accessToken: string,
  orderId: number,
): Promise<OrderSummary> {
  return apiRequest<OrderSummary>(`/api/v1/orders/${orderId}`, accessToken, {
    method: "PUT",
    body: JSON.stringify({ status: "COMPLETED" }),
  });
}

export function cancelOrder(
  accessToken: string,
  orderId: number,
): Promise<OrderSummary> {
  return apiRequest<OrderSummary>(`/api/v1/orders/${orderId}`, accessToken, {
    method: "PUT",
    body: JSON.stringify({ status: "CANCELLED" }),
  });
}

// The recipe fields we need to create a cart item.
export type CartRecipe = {
  recipe_id: number;
  name: string;
  description: string;
  base_price: string;
};

// Retrieve one recipe, including its base price, through the gateway.
export async function getRecipeForCart(
  recipeId: number,
  accessToken: string,
): Promise<CartRecipe> {
  return apiRequest<CartRecipe>(
    `/api/v1/recipes/${recipeId}`,
    accessToken,
  );
}

// Retrieve all recipes.
export async function getAllRecipes(accessToken: string): Promise<AllDrink[]> {
  return apiRequest<AllDrink[]>(
    `/api/v1/recommendations/available`,
    accessToken,
  );
}

// Retreive order summary including its orderitems via gateway

export function getOrders(accessToken: string): Promise<OrderSummary[]> {
  return apiRequest<OrderSummary[]>("/api/v1/orders/", accessToken)
}

export function getOrder(
  accessToken: string,
  orderId: number,
): Promise<OrderDetails> {
  return apiRequest<OrderDetails>(`/api/v1/orders/${orderId}`, accessToken);
}

export function addOrderItem(
  accessToken: string,
  orderId: number,
  recipeId: number,
): Promise<OrderItemSummary> {
  return apiRequest<OrderItemSummary>(
    `/api/v1/orders/${orderId}/order_items/`,
    accessToken,
    {
      method: "POST",
      body: JSON.stringify({ recipes_id: recipeId, quantity: 1 }),
    },
  );
}

export function updateOrderItem(
  accessToken: string,
  itemId: number,
  quantity: number,
): Promise<OrderItemSummary> {
  return apiRequest<OrderItemSummary>(
    `/api/v1/orders/order_items/${itemId}`,
    accessToken,
    {
      method: "PUT",
      body: JSON.stringify({ quantity }),
    },
  );
}

export function deleteOrderItem(
  accessToken: string,
  itemId: number,
): Promise<boolean> {
  return apiRequest<boolean>(
    `/api/v1/orders/order_items/${itemId}`,
    accessToken,
    { method: "DELETE" },
  );
}

async function getActiveOrders(accessToken: string): Promise<OrderSummary[]> {
  const allOrders = await getOrders(accessToken);
  return allOrders.filter(
    (order) => order.status === "OPEN" || order.status === "IN_PROGRESS",
  );
}

export function useOrders(accessToken: string) {
  const [orders, setOrders] = useState<OrderSummary[]>([])
  const [ordersError, setOrdersError] = useState<string | null>(null);

  const reloadOrders = useCallback(async () => {
    try {
      const activeOrders = await getActiveOrders(accessToken);
      setOrdersError(null);
      setOrders(activeOrders);
      return activeOrders;
    } catch (error) {
      setOrdersError(
        error instanceof Error ? error.message : "Unable to load orders",
      );
      return null;
    }
  }, [accessToken]);

  useEffect(() => {
    let ignore = false;

    async function loadOrders() {
      try {
        const activeOrders = await getActiveOrders(accessToken);
        if (!ignore) {
          setOrdersError(null);
          setOrders(activeOrders);
        }
      } catch (error) {
        if (!ignore) {
          setOrdersError(
            error instanceof Error ? error.message : "Unable to load orders",
          );
        }
      }
    }

    void loadOrders();
    return () => {
      ignore = true;
    };
  }, [accessToken]);

  return { orders, ordersError, reloadOrders };
}
