//author:Jason

export interface DiscountResponse {
    id: number;
    promo_code: string;
    rate: string | number;
    is_active: boolean;
    created_at: string;
    expired_at: string;
    recipe_ids: number[];
}

export interface DiscountCreate {
	promo_code: string;
	rate: number;
	is_active: boolean;
	expired_at: string;
	recipe_ids: number[];
};
