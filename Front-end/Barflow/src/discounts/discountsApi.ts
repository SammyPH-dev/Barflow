//author: Jason

import { apiRequest } from "../services/api";
import type { DiscountCreate, DiscountResponse, DiscountUpdate } from "./types";

const DISCOUNTS_PATH = "/api/v1/discounts/";

/** Fetches all discounts available to the authenticated user. */
export function getDiscounts(accessToken: string): Promise<DiscountResponse[]> {
    return apiRequest<DiscountResponse[]>(DISCOUNTS_PATH, accessToken);
}

/** Deletes a discount by ID and returns the API's success result. */
export function deleteDiscount(accessToken: string, discountId: number): Promise<boolean> {
    return apiRequest<boolean>(`${DISCOUNTS_PATH}${discountId}`, accessToken, {
        method: "DELETE",
    });
}

/** Creates a discount using the supplied details. */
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

/** Updates a discount's mutable fields and returns the saved discount. */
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