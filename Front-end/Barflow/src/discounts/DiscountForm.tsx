//author: Jason

import { useState, type SubmitEvent } from "react";
import { formatMoney } from "../inventory/utils/format";
import type { Recipe } from "../inventory/types";
import { createDiscount } from "./discountsApi";

type DiscountFormProps = {
	accessToken: string;
	recipes: Recipe[] | null;
	onCreated: () => void;
};

export default function DiscountForm({
	accessToken,
	recipes,
	onCreated,
}: DiscountFormProps) {
	const [promoCode, setPromoCode] = useState("");
	const [ratePercent, setRatePercent] = useState("");
	const [expiredAt, setExpiredAt] = useState("");
	const [isActive, setIsActive] = useState(true);
	const [selectedRecipeIds, setSelectedRecipeIds] = useState<number[]>([]);
	const [formError, setFormError] = useState<string | null>(null);
	const [successMessage, setSuccessMessage] = useState<string | null>(null);
	const [isSaving, setIsSaving] = useState(false);

	function toggleRecipe(recipeId: number) {
		setSelectedRecipeIds((currentIds) =>
			currentIds.includes(recipeId)
				? currentIds.filter((id) => id !== recipeId)
				: [...currentIds, recipeId],
		);
	}

	async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
		event.preventDefault();
		setFormError(null);
		setSuccessMessage(null);

		if (selectedRecipeIds.length === 0) {
			setFormError("Select at least one menu item.");
			return;
		}

		const percentage = Number(ratePercent);
		if (!Number.isFinite(percentage) || percentage <= 0 || percentage > 100) {
			setFormError("Enter a discount percentage greater than 0 and no more than 100.");
			return;
		}

		setIsSaving(true);
		try {
			await createDiscount(accessToken, {
				promo_code: promoCode,
				rate: percentage / 100,
				is_active: isActive,
				expired_at: expiredAt,
				recipe_ids: selectedRecipeIds,
			});

			setPromoCode("");
			setRatePercent("");
			setExpiredAt("");
			setIsActive(true);
			setSelectedRecipeIds([]);
			setSuccessMessage("Discount created.");
			onCreated();
		} catch (error) {
			setFormError(
				error instanceof Error ? error.message : "Could not create the discount.",
			);
		} finally {
			setIsSaving(false);
		}
	}

	return (
		<section className="discount-form-section" aria-labelledby="discount-form-title">
			<h3 id="discount-form-title">Create item discount</h3>
			<form className="discount-form" onSubmit={handleSubmit}>
				<label className="discount-form__field">
					Promo code
					<input
						type="text"
						value={promoCode}
						onChange={(event) => setPromoCode(event.target.value)}
						maxLength={50}
						required
					/>
				</label>

				<label className="discount-form__field">
					Discount percentage
					<input
						type="number"
						value={ratePercent}
						onChange={(event) => setRatePercent(event.target.value)}
						min="0.01"
						max="100"
						step="0.01"
						required
					/>
				</label>

				<label className="discount-form__field">
					Expires at
					<input
						type="datetime-local"
						value={expiredAt}
						onChange={(event) => setExpiredAt(event.target.value)}
						required
					/>
				</label>

				<label className="discount-form__active">
					<input
						type="checkbox"
						checked={isActive}
						onChange={(event) => setIsActive(event.target.checked)}
					/>
					Active
				</label>

				<fieldset className="discount-form__recipes">
					<legend>Apply to menu items</legend>
					{recipes === null ? (
						<p role="status">Loading menu items…</p>
					) : recipes.length === 0 ? (
						<p>No menu items are available.</p>
					) : (
						recipes.map((recipe) => (
							<label key={recipe.id} className="discount-form__recipe">
								<input
									type="checkbox"
									checked={selectedRecipeIds.includes(recipe.id)}
									onChange={() => toggleRecipe(recipe.id)}
								/>
								{recipe.name} ({formatMoney(recipe.priceCents)})
							</label>
						))
					)}
				</fieldset>

				{formError && <p role="alert">{formError}</p>}
				{successMessage && <p role="status">{successMessage}</p>}
				<button type="submit" disabled={isSaving || recipes === null}>
					{isSaving ? "Saving…" : "Create discount"}
				</button>
			</form>
		</section>
	);
}
