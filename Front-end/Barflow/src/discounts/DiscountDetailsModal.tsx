//author: Jason

import { formatMoney } from "../inventory/utils/format";
import type { Recipe } from "../inventory/types";
import type { DiscountResponse } from "./types";

type DiscountDetailsModalProps = {
	discount: DiscountResponse;
	recipes: Recipe[];
	onClose: () => void;
};

export default function DiscountDetailsModal({
	discount,
	recipes,
	onClose,
}: DiscountDetailsModalProps) {
	const selectedRecipes = recipes.filter((recipe) =>
		discount.recipe_ids.includes(recipe.id),
	);

	return (
		<div className="discount-modal-backdrop">
			<section
				className="discount-modal"
				role="dialog"
				aria-modal="true"
				aria-labelledby="discount-modal-title"
			>
				<button
					type="button"
					onClick={onClose}
					aria-label="Close discount details"
				>
					Close
				</button>
				<h3 id="discount-modal-title">{discount.promo_code}</h3>
				<p>{Number(discount.rate) * 100}% off</p>
				<p>Expires: {new Date(discount.expired_at).toLocaleString()}</p>
				<ul>
					{selectedRecipes.map((recipe) => {
						const savings = Math.round(
							recipe.priceCents * Number(discount.rate),
						);
						return (
							<li key={recipe.id}>
								{recipe.name}: {formatMoney(recipe.priceCents)} →{" "}
								{formatMoney(recipe.priceCents - savings)}
							</li>
						);
					})}
				</ul>
				{selectedRecipes.length === 0 && (
					<p>No matching menu items were found.</p>
				)}
			</section>
		</div>
	);
}
