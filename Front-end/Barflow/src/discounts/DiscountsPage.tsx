//author:Jason

import "./DiscountsPage.css";
import DeleteDiscountModal from "./DeleteDiscountModal";
import DiscountCard from "./DiscountCard";
import DiscountForm from "./DiscountForm";
import Sidebar from "../navigation/Sidebar";
import { useState } from "react";
import { useDiscounts } from "./useDiscounts";
import { isCurrentDiscount, isExpiredDiscount } from "./discountUtils";

import type { PageProps } from "../navigation/pageProps";
import type { DiscountResponse } from "./types";

/** Page props plus an optional menu item to preselect in the discount form. */
type DiscountsPageProps = PageProps & {
    /** Recipe ID passed from another page when starting a discount for that item. */
    preselectedRecipeId?: number | null;
};

/** Displays discount creation, discount lists, and deletion confirmation. */
export default function DiscountsPage({
    activePage,
    onNavigate,
    accessToken,
    preselectedRecipeId,
}: DiscountsPageProps) {
    const {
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
    } = useDiscounts(accessToken);
    const [selectedDiscount, setSelectedDiscount] = useState<DiscountResponse | null>(null);
    const [discountToDelete, setDiscountToDelete] = useState<DiscountResponse | null>(null);

    const currentDiscounts = discounts?.filter(isCurrentDiscount) ?? [];
    const inactiveDiscounts =
        discounts?.filter((discount) => !discount.is_active && !isExpiredDiscount(discount)) ?? [];
    const expiredDiscounts = discounts?.filter(isExpiredDiscount) ?? [];

    return (
        <div className="discounts-layout">
            <Sidebar activePage={activePage} onNavigate={onNavigate} />
            <main className="discounts-page">
                <header className="discounts-page__header">
                    <div>
                        <p className="discounts-page__eyebrow">MENU MANAGEMENT</p>
                        <h2>Discounts</h2>
                        <p className="discounts-page__subtitle">
                            Create product offers and preview their effect on the menu price.
                        </p>
                    </div>
                    <div className="discounts-page__summary">
                        <span>Active discounts</span>
                        <strong>{currentDiscounts.length}</strong>
                    </div>
                </header>

                <section
                    className="discounts-page__creator"
                    aria-label="Create a discount"
                >
                    <DiscountForm
                        key={selectedDiscount?.id ?? "new"}
                        viewedDiscount={selectedDiscount}
                        onClearView={() => setSelectedDiscount(null)}
                        accessToken={accessToken}
                        recipes={recipes}
                        recipeLoadError={recipeLoadError}
                        initialRecipeId={preselectedRecipeId}
                        onCreated={reload}
                    />
                </section>

                {deleteError && (
                    <p className="discounts-page__error-message" role="alert">
                        {deleteError}
                    </p>
                )}

                <div className="discounts-page__lists">
                    <section
                        className="discounts-page__list-section"
                        aria-labelledby="current-discounts-title"
                    >
                        <div className="discounts-page__section-heading">
                            <div>
                                <p className="discounts-page__eyebrow">AVAILABLE OFFERS</p>
                                <h3 id="current-discounts-title">Active discounts</h3>
                            </div>
                            <span className="discounts-page__count">
                                {currentDiscounts.length}
                            </span>
                        </div>
                        {loadError && (
                            <div className="discounts-page__error" role="alert">
                                <p>{loadError}</p>
                                <button type="button" onClick={reload}>
                                    Try again
                                </button>
                            </div>
                        )}
                        {!loadError && (recipes === null || discounts === null) && (
                            <p className="discounts-page__empty" role="status">
                                Loading discounts…
                            </p>
                        )}
                        {!loadError &&
                            discounts !== null &&
                            currentDiscounts.length === 0 && (
                            <p className="discounts-page__empty">
                                No discounts are currently active.
                            </p>
                            )}
                        {toggleError && (
                            <p className="discounts-page__error-message" role="alert">
                                {toggleError}
                            </p>
                        )}

                        <div className="discounts-list">
                            {currentDiscounts.map((discount) => (
                                <DiscountCard
                                    key={discount.id}
                                    discount={discount}
                                    isExpired={isExpiredDiscount(discount)}
                                    isInactive={false}
                                    isDeleting={isDeleting}
                                    isUpdating={isUpdating}
                                    onToggleActivate={toggleDiscount}
                                    onSelect={setSelectedDiscount}
                                    onDelete={setDiscountToDelete}
                                />
                            ))}
                        </div>
                    </section>

                    <section
                        className="discounts-page__list-section"
                        aria-labelledby="inactive-discounts-title"
                    >
                        <div className="discounts-page__section-heading">
                            <div>
                                <p className="discounts-page__eyebrow">DISABLED OFFERS</p>
                                <h3 id="inactive-discounts-title">Inactive discounts</h3>
                            </div>
                            <span className="discounts-page__count">
                                {inactiveDiscounts.length}
                            </span>
                        </div>

                        {!loadError && discounts !== null &&
                            (inactiveDiscounts.length === 0 ? (
                                <p className="discounts-page__empty">
                                    No inactive discounts.
                                </p>
                            ) : (
                                <div className="discounts-list">
                                    {inactiveDiscounts.map((discount) => (
                                        <DiscountCard
                                            key={discount.id}
                                            discount={discount}
                                            isExpired={isExpiredDiscount(discount)}
                                            isInactive
                                            isDeleting={isDeleting}
                                            isUpdating={isUpdating}
                                            onSelect={setSelectedDiscount}
                                            onDelete={setDiscountToDelete}
                                            onToggleActivate={toggleDiscount}
                                        />
                                    ))}
                                </div>
                            ))}
                    </section>

                    <section
                        className="discounts-page__list-section discounts-page__list-section--full"
                        aria-labelledby="expired-discounts-title"
                    >
                        <div className="discounts-page__section-heading">
                            <div>
                                <p className="discounts-page__eyebrow">PAST OFFERS</p>
                                <h3 id="expired-discounts-title">Expired discounts</h3>
                            </div>
                            <span className="discounts-page__count">
                                {expiredDiscounts.length}
                            </span>
                        </div>

                        {!loadError && discounts !== null &&
                            (expiredDiscounts.length === 0 ? (
                                <p className="discounts-page__empty">
                                    No expired discounts.
                                </p>
                            ) : (
                                <div className="discounts-list">
                                    {expiredDiscounts.map((discount) => (
                                        <DiscountCard
                                            key={discount.id}
                                            discount={discount}
                                            isExpired
                                            isInactive={false}
                                            isDeleting={isDeleting}
                                            isUpdating={isUpdating}
                                            onSelect={setSelectedDiscount}
                                            onDelete={setDiscountToDelete}
                                            onToggleActivate={toggleDiscount}
                                        />
                                    ))}
                                </div>
                            ))}
                    </section>
                </div>

                {discountToDelete && (
                    <DeleteDiscountModal
                        discount={discountToDelete}
                        onCancel={() => setDiscountToDelete(null)}
                        onConfirm={() => {
                            setDiscountToDelete(null);
                            void removeDiscount(discountToDelete);
                        }}
                    />
                )}
            </main>
        </div>
    );
}
