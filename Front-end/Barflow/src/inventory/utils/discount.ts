import { isCurrentDiscount } from "../../discounts/discountUtils"
import type { DiscountResponse } from "../../discounts/types"
import type { Recipe } from "../types"

// Savings of one discount on a price, in cents (same calculation as the preview of the Discounts page)
function savingsCents(priceCents: number, discount: DiscountResponse): number {
    const amountCents = Math.round(Number(discount.amount) * 100)
    if (!Number.isFinite(amountCents) || amountCents <= 0) return 0

    if (discount.discount_type === "percentage") {
        return Math.round((priceCents * amountCents) / 10_000)
    }
    return Math.min(priceCents, amountCents)
}

// Adds to each recipe the discount that applies right now (active, not expired, on that recipe).
// If several apply, the biggest one is kept
export function applyDiscounts(recipes: Recipe[], discounts: DiscountResponse[]): Recipe[] {
    const current = discounts.filter(isCurrentDiscount)

    return recipes.map((recipe) => {
        let bestCents = 0
        for (const discount of current) {
            if (discount.recipe_ids.includes(recipe.id)) {
                bestCents = Math.max(bestCents, savingsCents(recipe.priceCents, discount))
            }
        }
        return { ...recipe, discountCents: bestCents }
    })
}
