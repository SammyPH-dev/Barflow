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

/** Data, status flags, and actions exposed by the useDiscounts hook. */
type UseDiscountsResult = {
    /** Loaded menu items, or null while loading or if unavailable. */
    recipes: Recipe[] | null;
    /** Recipe-loading error, if one occurred. */
    recipeLoadError: string | null;
    /** Loaded discounts, or null while loading or if unavailable. */
    discounts: DiscountResponse[] | null;
    /** Combined initial-loading error, if one occurred. */
    loadError: string | null;
    /** Error from the most recent deletion attempt, if any. */
    deleteError: string | null;
    /** Whether a discount deletion is in progress. */
    isDeleting: boolean;
    /** Whether a discount update is in progress. */
    isUpdating: boolean;
    /** Error from the most recent active-status update, if any. */
    toggleError: string | null;
    /** Toggles a discount's active state and updates the local list. */
    toggleDiscount: (discount: DiscountResponse) => Promise<void>;
    /** Reloads recipes and discounts from the API. */
    reload: () => void;
    /** Deletes a discount and restores or reloads data if the request fails. */
    removeDiscount: (discount: DiscountResponse) => Promise<void>;
};

/** Loads discount data and provides actions for updating and deleting it. */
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

    /** Removes the discount optimistically, then reconciles state with the API result. */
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

    /** Sends the opposite active state to the API and stores the returned discount. */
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