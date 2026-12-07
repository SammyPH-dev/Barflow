import { useEffect, useState } from "react"
import Sidebar from "../navigation/Sidebar"
import type { PageProps } from "../navigation/pageProps"
import { ApiError } from "../services/api"
import TabSelection from "./tabs/TabSelection"
import type { Tab } from "./tabs/TabSelection"
import SupplierOrderTab from "./supplier-order-tab/SupplierOrderTab"
import InventoryTab from "./inventory-tab/InventoryTab"
import { getInventory, placeSupplierOrder } from "./inventoryApi"
import { getRecipes } from "./data/recipes"
import { getDiscounts } from "../discounts/discountsApi"
import { applyDiscounts } from "./utils/discount"
import { decimalToCents, formatMoney } from "./utils/format"
import { salesTaxCents } from "./utils/tax"
import type { InventoryItem, OrderLine, Recipe } from "./types"
import "./InventoryPage.css"

// Message shown to the user for a failed request
function errorMessage(error: unknown): string {
    if (error instanceof ApiError) {
        if (error.status === 401) return "Your session has expired. Log in again."
        if (error.status === 403) return "Only a Manager can do this."
        return error.message
    }
    return "Something went wrong. Try again."
}

type InventoryPageProps = PageProps & {
    onDiscountRecipe: (recipeId: number) => void // Discount button of a recipe: opens the Discounts page
}

export default function InventoryPage({ activePage, onNavigate, accessToken, onDiscountRecipe }: InventoryPageProps) {
    const [activeTab, setActiveTab] = useState<Tab>("inventory")

    // Ingredients and their stock, from the inventory service. null = not loaded yet
    const [ingredients, setIngredients] = useState<InventoryItem[] | null>(null)
    const [loadError, setLoadError] = useState<string | null>(null)

    // The supplier order being prepared. It is kept here, in the page, and not in a tab:
    // a tab is removed when the other one is shown, and its state would be lost
    const [orderLines, setOrderLines] = useState<OrderLine[]>([])
    const [confirmation, setConfirmation] = useState<string | null>(null) // shown after an order is placed
    const [orderError, setOrderError] = useState<string | null>(null) // shown if an order is refused
    const [isOrdering, setIsOrdering] = useState(false) // an order is being sent: the buttons wait

    // Adding 1 reloads the ingredients ("Try again", and after an order so the cards show the new stock)
    const [reloadCount, setReloadCount] = useState(0)

    // Loads the ingredients when the page opens, and each time reloadCount changes
    useEffect(() => {
        // ignores the answer if the page was left (or reloaded again) before it arrived
        let ignore = false

        getInventory(accessToken)
            .then((items) => {
                if (!ignore) {
                    setIngredients(items)
                    setLoadError(null)
                }
            })
            .catch((error) => {
                if (!ignore) {
                    setLoadError(errorMessage(error))
                }
            })

        return () => {
            ignore = true
        }
    }, [accessToken, reloadCount])

    //Load the Recipes (Added to remove the harcoded recipe list)
    const [recipes, setRecipes] = useState<Recipe[]>([])

    useEffect(() => {
        let ignore = false

        // The discounts only adjust the prices: if they cannot be loaded, the recipes are shown without them
        const discounts = getDiscounts(accessToken).catch((error) => {
            console.error("Failed to load discounts:", error)
            return []
        })

        Promise.all([getRecipes(accessToken), discounts])
            .then(([data, discountList]) => {
                if (!ignore) {
                    setRecipes(applyDiscounts(data, discountList))
                }
            })
            .catch((error) => {
                console.error("Failed to load recipes:", error)
            })

        return () => {
            ignore = true
        }
    }, [accessToken])

    function reloadInventory() {
        setReloadCount((count) => count + 1)
    }

    function clearMessages() {
        setConfirmation(null)
        setOrderError(null)
    }

    // "+" (on an ingredient card or in the Reorder stock tab) adds 1 package of that ingredient
    function addToOrder(item: InventoryItem) {
        clearMessages()
        setOrderLines((lines) => {
            const alreadyAdded = lines.some((line) => line.item.id === item.id)
            if (alreadyAdded) {
                // if already in the order, adds 1 more
                return lines.map((line) =>
                    line.item.id === item.id ? { ...line, quantity: line.quantity + 1 } : line
                )
            }
            return [...lines, { item, quantity: 1 }]
        })
    }

    // "-" / "+" of a line. A line that reaches 0 is removed from the order
    function changeQuantity(ingredientId: number, change: number) {
        clearMessages()
        setOrderLines((lines) =>
            lines
                .map((line) => (line.item.id === ingredientId ? { ...line, quantity: line.quantity + change } : line))
                .filter((line) => line.quantity > 0)
        )
    }

    // "Order" on one line, or "Order all the ingredients".
    // The lines are removed only once the service has accepted the order
    async function placeOrder(ingredientIds: number[]) {
        const ordered = orderLines.filter((line) => ingredientIds.includes(line.item.id))
        if (ordered.length === 0 || isOrdering) return

        clearMessages()
        setIsOrdering(true)
        try {
            const order = await placeSupplierOrder(accessToken, ordered)

            // the service's total is before tax, the tax is added here (same calculation as the tab's totals)
            const beforeTaxCents = decimalToCents(order.total)
            const withTaxCents = beforeTaxCents + salesTaxCents(beforeTaxCents)

            const names = ordered.map((line) => line.item.name).join(", ")
            setConfirmation(
                `Order #${String(order.id).padStart(5, "0")} placed: ${names}. Total paid: ${formatMoney(withTaxCents)}.`
            )
            setOrderLines((lines) => lines.filter((line) => !ingredientIds.includes(line.item.id)))

            // the order is received right away: reload so the cards show the new stock
            reloadInventory()
        } catch (error) {
            setOrderError(errorMessage(error))
        } finally {
            setIsOrdering(false)
        }
    }

    function renderTab() {
        if (loadError) {
            return (
                <div className="inventory_main">
                    <p className="inventory-page__status" role="alert">{loadError}</p>
                    <button type="button" className="inventory-page__retry" onClick={reloadInventory}>
                        Try again
                    </button>
                </div>
            )
        }

        if (ingredients === null) {
            return (
                <div className="inventory_main">
                    <p className="inventory-page__status" role="status">Loading the inventory…</p>
                </div>
            )
        }

        if (activeTab === "supplier-orders") {
            return (
                <SupplierOrderTab
                    ingredients={ingredients}
                    lines={orderLines}
                    confirmation={confirmation}
                    error={orderError}
                    isOrdering={isOrdering}
                    onAdd={addToOrder}
                    onChangeQuantity={changeQuantity}
                    onOrder={placeOrder}
                />
            )
        }

        return <InventoryTab recipes={recipes} ingredients={ingredients} onAddToOrder={addToOrder} onDiscountRecipe={onDiscountRecipe} />
    }

    return (
        <div className="inventory-layout">
            <Sidebar activePage={activePage} onNavigate={onNavigate} />
            <main className="inventory-page">
                <TabSelection activeTab={activeTab} onChange={setActiveTab} orderCount={orderLines.length} />
                {renderTab()}
            </main>
        </div>
    )
}
