//author: Jason

import { apiRequest } from "../services/api";
import type { DiscountCreate, DiscountResponse, DiscountUpdate } from "./types";

const DISCOUNTS_PATH = "/api/v1/discounts/";

export function getDiscounts(accessToken: string): Promise<DiscountResponse[]> {
    return apiRequest<DiscountResponse[]>(DISCOUNTS_PATH, accessToken);
}

export function deleteDiscount(accessToken: string, discountId: number): Promise<boolean> {
    return apiRequest<boolean>(`${DISCOUNTS_PATH}${discountId}`, accessToken, {
        method: "DELETE",
    });
}

export function createDiscount(
    accessToken: string,
    discount: DiscountCreate,
): Promise<DiscountResponse> {
    return apiRequest<DiscountResponse>(
        DISCOUNTS_PATH,
        accessToken, {

            method: "POST",
            body: JSON.stringify(discount),
        },
        15_000
    );
}

export function updateDiscount(
    accessToken: string,
    discount_id: number,
    discount: DiscountUpdate,
): Promise<DiscountResponse> {
    return apiRequest<DiscountResponse>(
        `${DISCOUNTS_PATH}${discount_id}`,
        accessToken,
        {
            method: "PUT",
            body: JSON.stringify(discount),
        },
        15_000
    );
}