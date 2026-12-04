//author:Jason

import { useEffect, useState } from "react";
import { getRecipes } from "../inventory/data/recipes";
import type { Recipe } from "../inventory/types";
import { deleteDiscount as deleteDiscountRequest, getDiscounts } from "./discountsApi";
import type { DiscountResponse } from "./types";

type UseDiscountsResult = {
    recipes: Recipe[] | null;
    discounts: DiscountResponse[] | null;
    loadError: string | null;
    deleteError: string | null;
    isDeleting: boolean;
    reload: () => void;
    removeDiscount: (discount: DiscountResponse) => Promise<void>;
};

export function useDiscounts(accessToken: string): UseDiscountsResult {
    const [recipes, setRecipes] = useState<Recipe[] | null>(null);
    const [discounts, setDiscounts] = useState<DiscountResponse[] | null>(null);
    const [loadError, setLoadError] = useState<string | null>(null);
    const [deleteError, setDeleteError] = useState<string | null>(null);
    const [isDeleting, setIsDeleting] = useState(false);
    const [reloadCount, setReloadCount] = useState(0);

    useEffect(() => {
        let ignore = false;

        Promise.all([getRecipes(accessToken), getDiscounts(accessToken)])
            .then(([recipeData, discountData]) => {
                if (!ignore) {
                    setRecipes(recipeData);
                    setDiscounts(discountData);
                    setLoadError(null);
                }
            })
            .catch((error: unknown) => {
                if (!ignore) {
                    setLoadError(
                        error instanceof Error ? error.message : "Could not load discounts.",
                    );
                }
            });

        return () => {
            ignore = true;
        };
    }, [accessToken, reloadCount]);

    function reload() {
        setReloadCount((count) => count + 1);
    }

    async function removeDiscount(discount: DiscountResponse) {
        if (!window.confirm(`Delete discount "${discount.promo_code}"?`)) {
            return;
        }

        const previousDiscounts = discounts;
        setDeleteError(null);
        setDiscounts((currentDiscounts) =>
            currentDiscounts?.filter((item) => item.id !== discount.id) ?? null,
        );
        setIsDeleting(true);

        try {
            const deleted = await deleteDiscountRequest(accessToken, discount.id);
            if (!deleted) {
                throw new Error("Could not delete the discount.");
            }
        } catch (error) {
            try {
                setDiscounts(await getDiscounts(accessToken));
            } catch {
                setDiscounts(previousDiscounts);
            }
            setDeleteError(
                error instanceof Error ? error.message : "Could not delete the discount.",
            );
        } finally {
            setIsDeleting(false);
        }
    }

    return {
        recipes,
        discounts,
        loadError,
        deleteError,
        isDeleting,
        reload,
        removeDiscount,
    };
}