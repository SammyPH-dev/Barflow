//author:Jason

import { useEffect, useState } from "react";
import { getRecipes } from "../inventory/data/recipes";
import type { Recipe } from "../inventory/types";
import {
    deleteDiscount as deleteDiscountRequest,
    getDiscounts,
    updateDiscount as updateDiscountRequest,
} from "./discountsApi";
import type { DiscountResponse } from "./types";

type UseDiscountsResult = {
    recipes: Recipe[] | null;
    recipeLoadError: string | null;
    discounts: DiscountResponse[] | null;
    loadError: string | null;
    deleteError: string | null;
    isDeleting: boolean;
    isUpdating: boolean;
    toggleError: string | null;
    toggleDiscount: (discount: DiscountResponse) => Promise<void>;
    reload: () => void;
    removeDiscount: (discount: DiscountResponse) => Promise<void>;
};

export function useDiscounts(accessToken: string): UseDiscountsResult {
    const [recipes, setRecipes] = useState<Recipe[] | null>(null);
    const [recipeLoadError, setRecipeLoadError] = useState<string | null>(null);
    const [discounts, setDiscounts] = useState<DiscountResponse[] | null>(null);
    const [loadError, setLoadError] = useState<string | null>(null);
    const [deleteError, setDeleteError] = useState<string | null>(null);
    const [isDeleting, setIsDeleting] = useState(false);
    const [reloadCount, setReloadCount] = useState(0);
    const [toggleError, setToggleError] = useState<string | null>(null);
    const [isUpdating, setIsUpdating] = useState(false);

    useEffect(() => {
        let ignore = false;

        Promise.allSettled([getRecipes(accessToken), getDiscounts(accessToken)])
            .then(([recipeResult, discountResult]) => {
                if (ignore) {
                    return;
                }

                const errors: string[] = [];
                if (recipeResult.status === "fulfilled") {
                    setRecipes(recipeResult.value);
                    setRecipeLoadError(null);
                } else {
                    const message =
                        recipeResult.reason instanceof Error
                            ? recipeResult.reason.message
                            : "Could not load menu items.";
                    setRecipeLoadError(message);
                    errors.push(message);
                }

                if (discountResult.status === "fulfilled") {
                    setDiscounts(discountResult.value);
                } else {
                    errors.push(
                        discountResult.reason instanceof Error
                            ? discountResult.reason.message
                            : "Could not load discounts.",
                    );
                }

                setLoadError(errors.length > 0 ? errors.join(" ") : null);
            });

        return () => {
            ignore = true;
        };
    }, [accessToken, reloadCount]);

    function reload() {
        setReloadCount((count) => count + 1);
    }

    async function removeDiscount(discount: DiscountResponse) {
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

    async function toggleDiscount(discount: DiscountResponse) {
        setToggleError(null);
        setIsUpdating(true);

        try {
            const updated = await updateDiscountRequest(accessToken, discount.id, {
                is_active: !discount.is_active,
            });

            setDiscounts((current) =>
                current?.map((item) => item.id === updated.id ? updated : item) ?? null,
            );
        } catch (error) {
            setToggleError(
                error instanceof Error ? error.message : "Could not update the discount."
            );
        } finally {
            setIsUpdating(false)
        }
    }

    return {
        recipes,
        recipeLoadError,
        discounts,
        loadError,
        deleteError,
        isDeleting,
        isUpdating,
        toggleError,
        toggleDiscount,
        reload,
        removeDiscount,
    };
}