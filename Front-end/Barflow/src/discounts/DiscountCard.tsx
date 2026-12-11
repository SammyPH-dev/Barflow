//author: Jason

import { Ban, Tag, Trash2 } from "lucide-react";
import { formatMoney } from "../inventory/utils/format";
import type { DiscountResponse } from "./types";

/** Data and actions required to render and manage one discount card. */
type DiscountCardProps = {
    /** Discount represented by this card. */
    discount: DiscountResponse;
    /** Whether the discount has passed its expiry date. */
    isExpired: boolean;
    /** Whether the discount is inactive but has not expired. */
    isInactive: boolean;
    /** Disables the delete action while a deletion is in progress. */
    isDeleting: boolean;
    /** Disables the active-status toggle while an update is in progress. */
    isUpdating: boolean;
    /** Requests that the discount's active state be toggled. */
    onToggleActivate: (discount: DiscountResponse) => void;
    /** Requests that the discount be selected for viewing. */
    onSelect: (discount: DiscountResponse) => void;
    /** Requests that the discount be selected for deletion confirmation. */
    onDelete: (discount: DiscountResponse) => void;
};

/** Displays a discount's details and its available management actions. */
export default function DiscountCard({
    discount,
    isExpired,
    isInactive,
    isDeleting,
    isUpdating,
    onToggleActivate,
    onSelect,
    onDelete,
}: DiscountCardProps) {
    return (
        <article
            className={`discounts-list__item${isExpired ? " discounts-list__item--expired" : ""}`}
        >
            <button
                type="button"
                className="discounts-list__details"
                onClick={() => onSelect(discount)}
            >
                <Tag size={32} aria-hidden="true" />
                <span>{discount.promo_code}</span>
                <span>
                    {discount.discount_type === "percentage"
                        ? `${Number(discount.amount)}% off`
                        : `${formatMoney(Math.round(Number(discount.amount) * 100))} off per item`}
                </span>
                <span>
                    {discount.recipe_ids.length}{" "}
                    {discount.recipe_ids.length === 1 ? "item" : "items"}
                </span>
                {isExpired || discount.is_active || isInactive ? (
                    <span
                        className={`discounts-list__status${isExpired ? " discounts-list__status--expired" : discount.is_active ? " discounts-list__status--active" : ""}`}
                    >
                        {isExpired ? "Expired" : discount.is_active ? "Active" : "Inactive"}
                    </span>
                ) : (
                    null
                )}
            </button>
            <button
                type="button"
                className="discounts-list__delete"
                aria-label={`Delete discount ${discount.promo_code}`}
                title="Delete discount"
                disabled={isDeleting}
                onClick={() => onDelete(discount)}
            >
                <Trash2 size={16} aria-hidden="true" />
            </button>
            <input
                type="checkbox"
                className="discounts-list__toggle"
                aria-label={`${discount.is_active ? "Deactivate" : "Activate"} discount ${discount.promo_code}`}
                title={`${discount.is_active ? "Deactivate" : "Activate"} discount ${discount.promo_code}`}
                checked={discount.is_active}
                disabled={isUpdating}
                onChange={() => onToggleActivate(discount)}
            />
            {isExpired && (
                <Ban className="discounts-list__expired-mark" aria-hidden="true" />
            )}
        </article>
    );
}