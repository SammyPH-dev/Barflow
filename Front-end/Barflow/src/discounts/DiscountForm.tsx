//author: Jason

import { useState, type SubmitEvent } from "react";
import { formatMoney } from "../inventory/utils/format";
import type { Recipe } from "../inventory/types";
import { createDiscount } from "./discountsApi";
import type { DiscountResponse, DiscountType } from "./types";

/** Converts an API date string to the local format expected by datetime-local inputs. */
function toDateTimeLocal(value: string): string {
	const date = new Date(value);
	if (Number.isNaN(date.getTime())) {
		return "";
	}
	const pad = (part: number) => String(part).padStart(2, "0");
	return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/** Parses a positive amount with at most two decimal places, or returns null. */
function parsePositiveAmount(value: string): number | null {
	const trimmedValue = value.trim();
	if (!/^(?:\d+(?:\.\d{1,2})?|\.\d{1,2})$/.test(trimmedValue)) {
		return null;
	}

	const parsedValue = Number(trimmedValue);
	return Number.isFinite(parsedValue) && parsedValue > 0 ? parsedValue : null;
}

/** Data and callbacks used by the discount creation form and price preview. */
type DiscountFormProps = {
	/** Access token used when creating the discount. */
	accessToken: string;
	/** Menu items available for selection, or null while they are loading. */
	recipes: Recipe[] | null;
	/** Error reported while loading menu items, if any. */
	recipeLoadError: string | null;
	/** Optional menu item to preselect when opening the form. */
	initialRecipeId?: number | null;
	/** Existing discount to display in the form and price preview. */
	viewedDiscount?: DiscountResponse | null;
	/** Clears the currently viewed discount and returns to a new form. */
	onClearView?: () => void;
	/** Called after a discount is successfully created. */
	onCreated: () => void;
};

/** Renders the discount creation form and a live price preview. */
export default function DiscountForm({
	accessToken,
	recipes,
	recipeLoadError,
	initialRecipeId,
	viewedDiscount = null,
	onClearView,
	onCreated,
}: DiscountFormProps) {
	const [promoCode, setPromoCode] = useState(viewedDiscount?.promo_code ?? "");
	const [discountType, setDiscountType] = useState<DiscountType>(
		viewedDiscount?.discount_type ?? "percentage",
	);
	const [amount, setAmount] = useState(
		viewedDiscount ? String(Number(viewedDiscount.amount)) : "",
	);
	const [expiredAt, setExpiredAt] = useState(
		viewedDiscount ? toDateTimeLocal(viewedDiscount.expired_at) : "",
	);
	const [isActive, setIsActive] = useState(viewedDiscount?.is_active ?? true);
	const [selectedRecipeId, setSelectedRecipeId] = useState<number | null>(
		viewedDiscount?.recipe_ids[0] ?? initialRecipeId ?? null,
	);
	const [formError, setFormError] = useState<string | null>(null);
	const [successMessage, setSuccessMessage] = useState<string | null>(null);
	const [isSaving, setIsSaving] = useState(false);

	const selectedRecipe = recipes?.find((recipe) => recipe.id === selectedRecipeId);
	const parsedAmount = parsePositiveAmount(amount);
	const isAmountValid =
		parsedAmount !== null &&
		(discountType === "fixed_amount" || parsedAmount <= 100);
	const savingsFor = (priceCents: number): number | null => {
		if (!isAmountValid || parsedAmount === null) {
			return null;
		}
		return discountType === "percentage"
			? Math.round((priceCents * Math.round(parsedAmount * 100)) / 10_000)
			: Math.min(priceCents, Math.round(parsedAmount * 100));
	};
	const previewRecipes = viewedDiscount
		? (recipes ?? []).filter((recipe) => viewedDiscount.recipe_ids.includes(recipe.id))
		: selectedRecipe
			? [selectedRecipe]
			: [];
	const previewItems = previewRecipes.flatMap((recipe) => {
		const savingsCents = savingsFor(recipe.priceCents);
		return savingsCents === null ? [] : [{ recipe, savingsCents }];
	});

	/** Validates the form, creates the discount, and reports the result in the UI. */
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
				{viewedDiscount && (
					<p className="discount-form__message" role="status">
						Viewing discount {viewedDiscount.promo_code}.{" "}
						<button type="button" onClick={onClearView}>
							New discount
						</button>
					</p>
				)}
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
						disabled={isSaving || viewedDiscount !== null || recipes === null || recipes.length === 0}
						aria-busy={isSaving}
					>
						{isSaving ? "Saving…" : "Create discount"}
					</button>
				</form>
			</section>
			<section className="discount-form__preview" aria-labelledby="discount-preview-title" aria-live="polite">
				<header className="discount-form__preview-header">
					<h3 id="discount-preview-title">Price preview</h3>
					{previewItems.length > 0 && (
						<span className="discount-form__preview-badge">Discount preview</span>
					)}
				</header>
				{previewItems.length > 0 ? (
					previewItems.map(({ recipe, savingsCents }) => (
						<div key={recipe.id} className="discount-form__preview-item">
							{recipe.imageUrl && (
								<img
									className="discount-form__preview-image"
									src={recipe.imageUrl}
									alt=""
								/>
							)}
							<div className="discount-form__preview-content">
								<h4 className="discount-form__preview-product">{recipe.name}</h4>
								{recipe.description && (
									<p className="discount-form__preview-description">{recipe.description}</p>
								)}
								<dl className="discount-form__preview-prices">
									<div className="discount-form__preview-row">
										<dt>Regular price</dt>
										<dd>{formatMoney(recipe.priceCents)}</dd>
									</div>
									<div className="discount-form__preview-row discount-form__preview-row--savings">
										<dt>Discount</dt>
										<dd>{formatMoney(-savingsCents)}</dd>
									</div>
									<div className="discount-form__preview-row discount-form__preview-row--total">
										<dt>New price</dt>
										<dd>{formatMoney(recipe.priceCents - savingsCents)}</dd>
									</div>
								</dl>
							</div>
						</div>
					))
				) : (
					<p className="discount-form__preview-empty">
						Choose a menu item and enter a discount to preview its new price.
					</p>
				)}
			</section>
		</div>
	);
}
