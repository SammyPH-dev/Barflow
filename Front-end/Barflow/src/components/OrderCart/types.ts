//author: Jason
import type { OrderSummary } from "../../services/orderTypes";

/** A drink or other menu item displayed in the current order. */
export interface CartItem {
    /** Unique cart-item identifier. */
    id: number;
    /** Identifier of the associated menu recipe. */
    recipeId: number;
    /** Display name of the item. */
    name: string;
    /** Description shown beneath the item name. */
    description: string;
    /** Optional selected modifiers shown with the item. */
    modifiers?: string;
    /** Number of units currently in the order. */
    quantity: number;
    /** Price of one unit, in dollars. */
    unitPrice: number;
}

/** Order data and callbacks required by the OrderCart component. */
export interface OrderCartProps {
    /** Currently selected order, or null when no order is selected. */
    selectedOrder: OrderSummary | null;
    /** Orders available in the table selector. */
    activeOrders: OrderSummary[];
    /** Items displayed in the selected order. */
    items: CartItem[];
    /** Sales-tax rate as a decimal fraction (for example, 0.15 for 15%). */
    taxRate: number;
    /** Selects an order from the table-order menu. */
    onSelectOrder?: (order: OrderSummary) => void | Promise<void>;
    /** Sets the quantity for a cart item. */
    onUpdateQuantity: (itemId: number, newQuantity: number) => void | Promise<void>;
    /** Completes checkout for the selected order. */
    onCheckout?: () => void | Promise<void>;
    /** Cancels the selected order. */
    onCancelOrder: () => void | Promise<void>;
    /** Creates a new order. */
    onCreateOrder?: () => void | Promise<void>;
}
