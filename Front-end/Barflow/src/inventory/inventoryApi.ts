import { apiRequest } from "../services/api"
import { getIngredientImage } from "./ingredientImages"
import type { Ingredient, InventoryItem, OrderLine, PlacedSupplierOrder, StockLevel } from "./types"

const INVENTORY = "/api/v1/inventory"

// Loads every ingredient with its usable stock, sorted by name (both lists come sorted by the service).
// The ingredient (package, price, shelf life) and its stock come from 2 routes, joined here by id.
export async function getInventory(accessToken: string): Promise<InventoryItem[]> {
    const [ingredientsResponse, stockResponse] = await Promise.all([
        apiRequest<{ ingredients: Ingredient[] }>(`${INVENTORY}/ingredients`, accessToken),
        apiRequest<{ stock: StockLevel[] }>(`${INVENTORY}/stock`, accessToken),
    ])

    const stockById = new Map(stockResponse.stock.map((level) => [level.ingredient_id, level]))

    return ingredientsResponse.ingredients.map((ingredient) => {
        const stock = stockById.get(ingredient.id)
        return {
            ...ingredient,
            // an ingredient without any usable lot has no stock
            usable_quantity: stock?.usable_quantity ?? "0.000",
            below_threshold: stock?.below_threshold ?? false,
            next_expiry: stock?.next_expiry ?? null,
            imageUrl: getIngredientImage(ingredient.name),
        }
    })
}

// Places a supplier order (Manager only). It is received right away: the stock goes up immediately.
// Only the number of packages is sent: the service takes the sizes and prices from the ingredients.
export async function placeSupplierOrder(accessToken: string, lines: OrderLine[]): Promise<PlacedSupplierOrder> {
    return apiRequest<PlacedSupplierOrder>(`${INVENTORY}/supplier-orders`, accessToken, {
        method: "POST",
        body: JSON.stringify({
            lines: lines.map((line) => ({ ingredient_id: line.item.id, packages: line.quantity })),
        }),
    })
}
