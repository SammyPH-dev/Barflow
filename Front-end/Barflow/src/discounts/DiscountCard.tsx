//author: Jason

import { Ban, Tag, Trash2 } from "lucide-react";
import type { DiscountResponse } from "./types";

type DiscountCardProps = {
    discount: DiscountResponse;
    isExpired: boolean;
    isDeleting: boolean;
    onSelect: (discount: DiscountResponse) => void;
    onDelete: (discount: DiscountResponse) => void;
};

export default function DiscountCard({
    discount,
    isExpired,
    isDeleting,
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
                <span>{Number(discount.rate) * 100}% off</span>
                <span>
                    {discount.recipe_ids.length}{" "}
                    {discount.recipe_ids.length === 1 ? "item" : "items"}
                </span>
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
            {isExpired && (
                <Ban className="discounts-list__expired-mark" aria-hidden="true" />
            )}
        </article>
    );
}