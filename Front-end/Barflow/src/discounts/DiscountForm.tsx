//author: Jason

import { useState, type SubmitEvent } from "react";
import { formatMoney } from "../inventory/utils/format";
import type { Recipe } from "../inventory/types";
import { createDiscount } from "./discountsApi";
import type { DiscountType } from "./types";

function parsePositiveAmount(value: string): number | null {
	const trimmedValue = value.trim();
	if (!/^(?:\d+(?:\.\d{1,2})?|\.\d{1,2})$/.test(trimmedValue)) {
		return null;
	}

	const parsedValue = Number(trimmedValue);
	return Number.isFinite(parsedValue) && parsedValue > 0 ? parsedValue : null;
}

type DiscountFormProps = {
	accessToken: string;
	recipes: Recipe[] | null;
	recipeLoadError: string | null;
	initialRecipeId?: number | null;
	onCreated: () => void;
};

export default function DiscountForm({
	accessToken,
	recipes,
	recipeLoadError,
	initialRecipeId,
	onCreated,
}: DiscountFormProps) {
	const [promoCode, setPromoCode] = useState("");
	const [discountType, setDiscountType] = useState<DiscountType>("percentage");
	const [amount, setAmount] = useState("");
	const [expiredAt, setExpiredAt] = useState("");
	const [isActive, setIsActive] = useState(true);
	const [selectedRecipeId, setSelectedRecipeId] = useState<number | null>(initialRecipeId ?? null);
	const [formError, setFormError] = useState<string | null>(null);
	const [successMessage, setSuccessMessage] = useState<string | null>(null);
	const [isSaving, setIsSaving] = useState(false);

	const selectedRecipe = recipes?.find((recipe) => recipe.id === selectedRecipeId);
	const parsedAmount = parsePositiveAmount(amount);
	const isAmountValid =
		parsedAmount !== null &&
		(discountType === "fixed_amount" || parsedAmount <= 100);
	const previewSavingsCents =
		selectedRecipe && isAmountValid && parsedAmount !== null
			? discountType === "percentage"
				? Math.round(
						(selectedRecipe.priceCents * Math.round(parsedAmount * 100)) /
							10_000,
					)
				: Math.min(
						selectedRecipe.priceCents,
						Math.round(parsedAmount * 100),
					)
			: null;

	async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
		event.preventDefault();
		setFormError(null);
		setSuccessMessage(null);

		if (selectedRecipeId === null) {
			setFormError("Select a menu item.");
			return;
		}

		const parsedAmount = parsePositiveAmount(amount);
		if (parsedAmount === null) {
			setFormError("Enter an amount greater than 0 with up to two decimal places.");
			return;
		}
		if (discountType === "percentage" && parsedAmount > 100) {
			setFormError("Enter a percentage no greater than 100.");
			return;
		}

		setIsSaving(true);
		try {
			await createDiscount(accessToken, {
				promo_code: promoCode,
				discount_type: discountType,
				amount: parsedAmount,
				is_active: isActive,
				expired_at: expiredAt,
				recipe_ids: [selectedRecipeId],
			});

			setPromoCode("");
			setDiscountType("percentage");
			setAmount("");
			setExpiredAt("");
			setIsActive(true);
			setSelectedRecipeId(null);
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
		<div className="discount-form-layout">
			<section className="discount-form-section" aria-labelledby="discount-form-title">
				<div className="discount-form-section__heading">
					<p className="discount-form__eyebrow">NEW OFFER</p>
					<h3 id="discount-form-title">Create item discount</h3>
					<p className="discount-form-section__description">
						Set the discount and see the updated item price instantly.
					</p>
				</div>
				<form className="discount-form" onSubmit={handleSubmit}>
					<label className="discount-form__field discount-form__field--promo">
						Promo code
						<input
							type="text"
							value={promoCode}
							onChange={(event) => setPromoCode(event.target.value)}
							maxLength={50}
							required
						/>
					</label>

					<fieldset className="discount-form__type-field">
						<legend>Discount type</legend>
						<div className="discount-form__type-toggle">
							<label
								className={`discount-form__type-option${
									discountType === "percentage"
										? " discount-form__type-option--selected"
										: ""
								}`}
							>
								<input
									type="radio"
									name="discountType"
									value="percentage"
									checked={discountType === "percentage"}
									onChange={() => setDiscountType("percentage")}
								/>
								<span className="discount-form__type-symbol">%</span>
								<span>Percentage</span>
							</label>
							<label
								className={`discount-form__type-option${
									discountType === "fixed_amount"
										? " discount-form__type-option--selected"
										: ""
								}`}
							>
								<input
									type="radio"
									name="discountType"
									value="fixed_amount"
									checked={discountType === "fixed_amount"}
									onChange={() => setDiscountType("fixed_amount")}
								/>
								<span className="discount-form__type-symbol">$</span>
								<span>Fixed amount</span>
							</label>
						</div>
					</fieldset>

					<label className="discount-form__field discount-form__field--amount">
						{discountType === "percentage" ? "Discount percentage" : "Amount per item ($)"}
						<input
							type="number"
							value={amount}
							onChange={(event) => setAmount(event.target.value)}
							min="0.01"
							max={discountType === "percentage" ? "100" : undefined}
							step="0.01"
							required
						/>
					</label>

					{recipes === null ? (
						<p
							className="discount-form__product-status"
							role={recipeLoadError ? "alert" : "status"}
						>
							{recipeLoadError ?? "Loading menu items…"}
						</p>
					) : recipes.length === 0 ? (
						<p className="discount-form__product-status">
							No menu items are available.
						</p>
					) : (
						<label className="discount-form__field discount-form__field--product">
							Menu item
							<select
								value={selectedRecipe ? selectedRecipe.id : ""}
								onChange={(event) =>
									setSelectedRecipeId(
										event.target.value === "" ? null : Number(event.target.value),
									)
								}
								required
							>
								<option value="">Select a menu item</option>
								{recipes.map((recipe) => (
									<option key={recipe.id} value={recipe.id}>
										{recipe.name} ({formatMoney(recipe.priceCents)})
									</option>
								))}
							</select>
						</label>
					)}

					<label className="discount-form__field discount-form__field--expiry">
						Expires at
						<input
							type="datetime-local"
							value={expiredAt}
							onChange={(event) => setExpiredAt(event.target.value)}
							required
						/>
					</label>

					<label className="discount-form__active discount-form__active--field">
						<input
							type="checkbox"
							checked={isActive}
							onChange={(event) => setIsActive(event.target.checked)}
						/>
						Active
					</label>

					{formError && (
						<p className="discount-form__message" role="alert">
							{formError}
						</p>
					)}
					{successMessage && (
						<p className="discount-form__message" role="status">
							{successMessage}
						</p>
					)}
					<button
						className="discount-form__submit"
						type="submit"
						disabled={isSaving || recipes === null || recipes.length === 0}
						aria-busy={isSaving}
					>
						{isSaving ? "Saving…" : "Create discount"}
					</button>
				</form>
			</section>
			<section className="discount-form__preview" aria-labelledby="discount-preview-title" aria-live="polite">
				<header className="discount-form__preview-header">
					<h3 id="discount-preview-title">Price preview</h3>
					{selectedRecipe && previewSavingsCents !== null && (
						<span className="discount-form__preview-badge">Discount preview</span>
					)}
				</header>
				{selectedRecipe && previewSavingsCents !== null ? (
					<>
						{selectedRecipe.imageUrl && (
							<img
								className="discount-form__preview-image"
								src={selectedRecipe.imageUrl}
								alt=""
							/>
						)}
						<div className="discount-form__preview-content">
							<h4 className="discount-form__preview-product">{selectedRecipe.name}</h4>
							{selectedRecipe.description && (
								<p className="discount-form__preview-description">{selectedRecipe.description}</p>
							)}
							<dl className="discount-form__preview-prices">
								<div className="discount-form__preview-row">
									<dt>Regular price</dt>
									<dd>{formatMoney(selectedRecipe.priceCents)}</dd>
								</div>
								<div className="discount-form__preview-row discount-form__preview-row--savings">
									<dt>Discount</dt>
									<dd>{formatMoney(-previewSavingsCents)}</dd>
								</div>
								<div className="discount-form__preview-row discount-form__preview-row--total">
									<dt>New price</dt>
									<dd>{formatMoney(selectedRecipe.priceCents - previewSavingsCents)}</dd>
								</div>
							</dl>
							<p className="discount-form__preview-note">Price per item, before tax.</p>
						</div>
					</>
				) : (
					<p className="discount-form__preview-empty">
						Choose a menu item and enter a discount to preview its new price.
					</p>
				)}
			</section>
		</div>
	);
}
