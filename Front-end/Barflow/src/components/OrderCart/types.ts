//author: Jason
import type { OrderSummary } from "../../services/orderTypes";
export interface CartItem {
    id: number;
    recipeId: number;
    name: string;
    description: string;
    modifiers?: string;
    quantity: number;
    unitPrice: number;
}
export interface OrderCartProps {
    selectedOrder: OrderSummary | null;
    activeOrders: OrderSummary[];
    items: CartItem[];
    taxRate: number;
    onSelectOrder?: (order: OrderSummary) => void | Promise<void>;
    onUpdateQuantity: (itemId: number, newQuantity: number) => void | Promise<void>;
    onCheckout?: () => void | Promise<void>;
    onCancelOrder: () => void | Promise<void>;
    onCreateOrder?: () => void | Promise<void>;
}
