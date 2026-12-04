//author:Jason

import "./DiscountsPage.css";
import DiscountCard from "./DiscountCard";
import DiscountDetailsModal from "./DiscountDetailsModal";
import DiscountForm from "./DiscountForm";
import Sidebar from "../navigation/Sidebar";
import { useState } from "react";
import { useDiscounts } from "./useDiscounts";
import { isCurrentDiscount, isExpiredDiscount } from "./discountUtils";

import type { PageProps } from "../navigation/pageProps";
import type { DiscountResponse } from "./types";

export default function DiscountsPage({
    activePage,
    onNavigate,
    accessToken,
}: PageProps) {
    const {
        recipes,
        discounts,
        loadError,
        deleteError,
        isDeleting,
        reload,
        removeDiscount,
    } = useDiscounts(accessToken);
    const [selectedDiscount, setSelectedDiscount] = useState<DiscountResponse | null>(null);

    const currentDiscounts = discounts?.filter(isCurrentDiscount) ?? [];
    const expiredDiscounts = discounts?.filter(isExpiredDiscount) ?? [];

    return (
        <div className="discounts-layout">
            <Sidebar activePage={activePage} onNavigate={onNavigate} />
            <main className="discounts-page">
                <h2>Discounts</h2>

                <DiscountForm
                    accessToken={accessToken}
                    recipes={recipes}
                    onCreated={reload}
                />

                {deleteError && <p role="alert">{deleteError}</p>}

                <section aria-labelledby="current-discounts-title">
                    <h3 id="current-discounts-title">Active item discounts</h3>
                    {loadError && (
                        <div className="discounts-page__error" role="alert">
                            <p>{loadError}</p>
                            <button
                                type="button"
                                onClick={reload}
                            >
                                Try again
                            </button>
                        </div>
                    )}
                    {!loadError && (recipes === null || discounts === null) && (
                        <p role="status">Loading discounts…</p>
                    )}
                    {!loadError && discounts !== null && currentDiscounts.length === 0 && (
                        <p>No discounts are currently active.</p>
                    )}

                    <div className="discounts-list">
                        {currentDiscounts.map((discount) => (
                            <DiscountCard
                                key={discount.id}
                                discount={discount}
                                isExpired={isExpiredDiscount(discount)}
                                isDeleting={isDeleting}
                                onSelect={setSelectedDiscount}
                                onDelete={(item) => void removeDiscount(item)}
                            />
                        ))}
                    </div>
                </section>

                <section aria-labelledby="expired-discounts-title">
                    <h3 id="expired-discounts-title">Expired item discounts</h3>
                    {!loadError && discounts !== null && (
                        expiredDiscounts.length === 0 ? (
                            <p>No expired item discounts.</p>
                        ) : (
                            <div className="discounts-list">
                                {expiredDiscounts.map((discount) => (
                                    <DiscountCard
                                        key={discount.id}
                                        discount={discount}
                                        isExpired
                                        isDeleting={isDeleting}
                                        onSelect={setSelectedDiscount}
                                        onDelete={(item) => void removeDiscount(item)}
                                    />
                                ))}
                            </div>
                        )
                    )}
                </section>

                {selectedDiscount && (
                    <DiscountDetailsModal
                        discount={selectedDiscount}
                        recipes={recipes ?? []}
                        onClose={() => setSelectedDiscount(null)}
                    />
                )}
            </main>
        </div>
    );
}
