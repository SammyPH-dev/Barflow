import { useState } from "react"
import IngredientCard from "./IngredientCard"
import AddedToOrderPopup from "../card-details/AddedToOrderPopup"
import RecipeCard from "./RecipeCard"
import type { InventoryItem, Recipe } from "../types"
import "./InventoryTab.css"

type InventoryTabProps = {
    recipes: Recipe[]
    ingredients: InventoryItem[]
    onAddToOrder: (item: InventoryItem) => void // "+" on an ingredient card
    onDiscountRecipe: (recipeId: number) => void // Discount button in a recipe's details
}

export default function InventoryTab({ recipes, ingredients, onAddToOrder, onDiscountRecipe }: InventoryTabProps) {
    // The ingredient just added with a "+": shows the confirmation popup. null = no popup
    const [addedItem, setAddedItem] = useState<InventoryItem | null>(null)

    function addToOrder(item: InventoryItem) {
        onAddToOrder(item)
        setAddedItem(item)
    }

    return (
        <div className="inventory_main">

            <h2>Inventory</h2>
            
            <section>
                <h3>Recipes</h3>
                <div className="card-grid">
                    {recipes.map((recipe) => (
                        <RecipeCard key={recipe.id} recipe={recipe} onDiscount={() => onDiscountRecipe(recipe.id)} />
                    ))}
                </div>
            </section>

            <section>
                <h3>Ingredients</h3>
                <div className="card-grid">
                    {ingredients.map((item) => (
                        <IngredientCard key={item.id} item={item} onAdd={() => addToOrder(item)} />
                    ))}
                </div>
            </section>

            {addedItem && <AddedToOrderPopup item={addedItem} onClose={() => setAddedItem(null)} />}
        </div>
    )
}
