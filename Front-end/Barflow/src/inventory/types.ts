export type MesureUnit = "ml" | "g" | "unit"

// A recipe card. There is no recipe endpoint yet, so recipes stay mock data.
// Money is in cents (whole numbers), never in floats: 1400 = 14.00 $.
export type Recipe = {
    id: number
    name: string
    description: string
    imageUrl: string
    priceCents: number // regular price
    discountCents: number // 0 = no discount
}

// What GET /api/v1/inventory/ingredients returns for one ingredient.
// Quantities and money are strings like "750.000" and "28.00", never floats.
export type Ingredient = {
    id: number
    name: string
    mesure_unit: MesureUnit
    reorder_threshold: number
    shelf_life_days: number | null // null = never expires
    package_size: string // one package sold by the supplier, in mesure_unit (ex: "750.000" ml)
    package_price: string // price of one package (ex: "28.00")
}

// What GET /api/v1/inventory/stock returns for one ingredient.
export type StockLevel = {
    ingredient_id: number
    name: string
    mesure_unit: MesureUnit
    usable_quantity: string
    reorder_threshold: number
    below_threshold: boolean
    next_expiry: string | null // YYYY-MM-DD
}

// An ingredient joined with its stock: what the cards display.
export type InventoryItem = Ingredient & {
    usable_quantity: string
    below_threshold: boolean
    next_expiry: string | null
    imageUrl?: string // front end only: the inventory service has no images
}

// One ingredient added to the supplier order being prepared (Reorder stock tab).
// quantity = number of packages (ex: 2 bottles of 750 ml).
export type OrderLine = {
    item: InventoryItem
    quantity: number
}

// One ingredient taken from (or given back to) the stock for a client order
export type StockItem = {
    ingredient_id: number
    quantity: number // in the ingredient's unit (ml / g / unit)
}

// What POST /api/v1/inventory/deductions returns
export type DeductionResult = {
    order_id: number
    success: boolean // false = not enough stock, nothing was deducted
}

// What POST /api/v1/inventory/supplier-orders returns (only the fields the page uses).
export type PlacedSupplierOrder = {
    id: number
    total: string // ex: "56.00"
}
