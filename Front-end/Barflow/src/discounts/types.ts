//author:Jason

/** Supported ways to calculate a discount. */
export type DiscountType = "percentage" | "fixed_amount";

/** Discount data returned by the API. */
export interface DiscountResponse {
    /** Unique discount identifier. */
    id: number;
    /** Code customers use to identify the offer. */
    promo_code: string;
    /** Whether the amount is a percentage or fixed currency value. */
    discount_type: DiscountType;
    /** Discount value; its meaning depends on discount_type. */
    amount: string | number;
    /** Whether the discount is enabled. */
    is_active: boolean;
    /** Timestamp when the discount was created. */
    created_at: string;
    /** Timestamp when the discount expires. */
    expired_at: string;
    /** IDs of menu recipes covered by the discount. */
    recipe_ids: number[];
}

/** Fields sent to the API when creating a discount. */
export interface DiscountCreate {
	promo_code: string;
	discount_type: DiscountType;
	amount: number;
	is_active: boolean;
	expired_at: string;
	recipe_ids: number[];
}

/** Mutable discount fields accepted by the update API. */
export interface DiscountUpdate {
    /** New enabled/disabled state for the discount. */
    is_active: boolean
}
