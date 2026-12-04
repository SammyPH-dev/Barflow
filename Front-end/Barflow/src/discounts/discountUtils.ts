//author:Jason

import type { DiscountResponse } from "./types";

export function isCurrentDiscount(discount: DiscountResponse): boolean {
    const expiresAt = Date.parse(discount.expired_at);
    return discount.is_active && Number.isFinite(expiresAt) && expiresAt > Date.now();
}

export function isExpiredDiscount(discount: DiscountResponse): boolean {
    const expiresAt = Date.parse(discount.expired_at);
    return Number.isFinite(expiresAt) && expiresAt <= Date.now();
}