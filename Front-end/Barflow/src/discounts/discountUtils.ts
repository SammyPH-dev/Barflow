//author:Jason

import type { DiscountResponse } from "./types";

/** Returns true when a discount is active and has a valid future expiry date. */
export function isCurrentDiscount(discount: DiscountResponse): boolean {
    const expiresAt = Date.parse(discount.expired_at);
    return discount.is_active && Number.isFinite(expiresAt) && expiresAt > Date.now();
}

/** Returns true when a discount has a valid expiry date that has passed. */
export function isExpiredDiscount(discount: DiscountResponse): boolean {
    const expiresAt = Date.parse(discount.expired_at);
    return Number.isFinite(expiresAt) && expiresAt <= Date.now();
}