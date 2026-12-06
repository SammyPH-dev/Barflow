// author: Jason

export type OrderStatus =
    |"OPEN"
    | "IN_PROGRESS"
    | "COMPLETED"
    | "CANCELLED";

export interface OrderSummary {
    id: number;
    table_number: string | null;
    status: OrderStatus;
    created_at: string;
    discount_amount?: string | number;
    tax_gst?: string | number;
    tax_qst?: string | number;
}

export interface OrderItemSummary {
    id: number;
    order_id: number;
    recipes_id: number;
    quantity: number;
    unit_price: string;
    line_total: string;
    special_instructions: string | null;
}

export interface OrderDetails extends OrderSummary {
    items: OrderItemSummary[];
}