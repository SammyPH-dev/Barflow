//author:Jason

export type DiscountType = "percentage" | "fixed_amount";

export interface DiscountResponse {
    id: number;
    promo_code: string;
    discount_type: DiscountType;
    amount: string | number;
    is_active: boolean;
    created_at: string;
    expired_at: string;
    recipe_ids: number[];
}

export interface DiscountCreate {
	promo_code: string;
	discount_type: DiscountType;
	amount: number;
	is_active: boolean;
	expired_at: string;
	recipe_ids: number[];
}

export interface DiscountUpdate {
    is_active: boolean
}
