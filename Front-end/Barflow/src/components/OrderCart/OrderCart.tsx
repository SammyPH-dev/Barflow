//author: Jason Bussiere

import type { OrderCartProps } from './types'
import './OrderCart.css'
import { useState, useEffect, useId, useRef } from 'react';
import {
    Armchair,
    ChevronDown,
    Minus,
    Plus,
    ArrowRight,
    Check,
} from 'lucide-react';

/** Displays the selected order, its items, totals, and order actions. */
export function OrderCart({
    selectedOrder,
    taxRate,
    items,
    activeOrders,
    onSelectOrder,
    onUpdateQuantity,
    onCheckout,
    onCancelOrder,
    onCreateOrder
}: OrderCartProps) {
    
    const totalDrinks = items.reduce((sum, item) => sum + (item.quantity ?? 0), 0);
    const subtotal = items.reduce((sum, item) => sum + item.unitPrice * (item.quantity ?? 0), 0);
    const discountAmount = Number(selectedOrder?.discount_amount ?? 0);
    const discountedSubtotal = Math.max(0, subtotal - discountAmount);
    const taxAmount =
        Number(selectedOrder?.tax_gst ?? 0) +
        Number(selectedOrder?.tax_qst ?? 0);
    const totalToPay = discountedSubtotal + taxAmount;
    const [isTableMenuOpen, setIsTableMenuOpen] = useState(false);
    const menuId = useId();
    const menuWrapperRef = useRef<HTMLDivElement>(null);
    const selectorButtonRef = useRef<HTMLButtonElement>(null);
    const activeOrder = selectedOrder;

    /** Dismisses the menu on outside clicks or Escape; Escape restores focus. */
    useEffect(() => {
    if (!isTableMenuOpen) return;

    const handlePointerDown = (event: PointerEvent) => {
    if (
        event.target instanceof Node &&
        !menuWrapperRef.current?.contains(event.target)
    ) {
        setIsTableMenuOpen(false);
    }
    };

    const handleKeyDown = (event: KeyboardEvent) => {
        if (event.key === "Escape") {
            setIsTableMenuOpen(false);
            selectorButtonRef.current?.focus();
        }
    };

    document.addEventListener("pointerdown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);

    return () => {
        document.removeEventListener("pointerdown", handlePointerDown);
        document.removeEventListener("keydown", handleKeyDown);
    };
}, [isTableMenuOpen]);


    return (
        <aside className="order-cart">
            {/* HEADER & TABLE CONTEXT */}
            <header className="cart-header">
                <div className="cart-title-row">
                    <h2>Current Order</h2>

                </div>
                <button type="button" className="new-order-button" onClick={() => void onCreateOrder?.()}>New Order
                    </button>

                    {/* TABLE DROPDOWN */}
                    <div className="table-selector-wrapper" ref={menuWrapperRef}>
                        <button
                            ref={selectorButtonRef}
                            type="button"
                            className="table-selector"
                            aria-expanded={isTableMenuOpen}
                            aria-controls={menuId}
                            onClick={() => setIsTableMenuOpen((open) => !open)}
                        >
                            <div className="table-selector-left">
                            <Armchair size={20} aria-hidden="true" />
                            </div>

                            <div className="table-inform">
                            <strong>{activeOrder?.table_number ?? "Select an order"}</strong>
                            {activeOrder && (
                                <span className="table-servername-guestcount">
                                {activeOrder.status}
                                </span>
                            )}
                            </div>
                            

                            <ChevronDown size={16} className="chevron-icon" aria-hidden="true" />
                        </button>
                        <div
                            id={menuId}
                            className="table-order-menu"
                            role="group"
                            aria-label="Active table orders"
                            hidden={!isTableMenuOpen}
                        >
                            {activeOrders.length === 0 ? (
                            <p className="table-order-empty">No active table orders</p>
                            ) : (
                            activeOrders.map((order) => (
                                <button
                                key={order.id}
                                type="button"
                                className="table-order-option"
                                aria-pressed={order.id === selectedOrder?.id}
                                onClick={() => {
                                    onSelectOrder?.(order);
                                    setIsTableMenuOpen(false);
                                    selectorButtonRef.current?.focus();
                                }}
                                >
                                <Armchair size={18} aria-hidden="true" />
                                <span>
                                    <strong>{order.table_number ?? `Order ${order.id}`}</strong>
                                    <small>{`ORD-${order.id}`} · {order.status}
                                    </small>
                                </span>
                                </button>
                            ))
                            )}
                        </div>
                        </div>

                <div className="table-order-number">
                    <span >
                        {activeOrder
                            ? `ORD-${activeOrder.id}  · ${activeOrder.status} · ${new Date(activeOrder.created_at).toLocaleTimeString()}`
                            : "No order selected"}
                    </span>
                </div>
            </header>

            {/* ITEMS LIST */}
            <section className="cart-items">
                <div className="round-header">
                    <span className="round-title">NEW ORDER</span>
                    <span>
                        {totalDrinks} {totalDrinks > 1 ? 'drinks' : 'drink'}
                    </span>
                </div>

                {items.length === 0 ? (
                    <p className="item-modifiers">No items on the order</p>
                ) : (
                    <ul className="cart-items-list">
                        {items.map((item) => (
                            <li key={item.id} className="cart-item">
                            <div className="item-top-row">
                                <strong>{item.name}</strong>
                                <span>{(item.unitPrice * (item.quantity ?? 0)).toFixed(2)} $</span>
                            </div>
                            <span className="item-desc-label">{item.description}</span>

                            {item.modifiers && <p className="item-modifiers">{item.modifiers}</p>}

                            <div className="item-control-rows">
                                <div className="quantity-stepper">
                                    <button type="button" onClick={() =>
                                        onUpdateQuantity(item.id, (item.quantity ?? 0) - 1)
                                    } aria-label="remove"> <Minus size={14} />
                                    </button>
                                    <span>{item.quantity ?? 0}</span>
                                    <button type="button" onClick={() =>
                                        onUpdateQuantity(item.id, (item.quantity ?? 0) + 1)
                                    } aria-label="add"> <Plus size={14} />
                                    </button>
                                </div>

                                <span className="unit-price">{item.unitPrice.toFixed(2)} $ each</span>
                            </div>
                        </li>
                        ))}
                    </ul>
                )}

            </section>

            {/* TOTALS */}
            <section className="cart-totals">
                <div className="total-row">
                    <span>Subtotal</span>
                    <span>{subtotal.toFixed(2)} $</span>
                </div>
                {discountAmount > 0 && (
                    <div className="total-row discount-total-row">
                        <span>Discount</span>
                        <span>-{discountAmount.toFixed(2)} $</span>
                    </div>
                )}
                <div className="total-row">
                    <span>Sales tax ({Math.round(taxRate * 100)} %)</span>
                    <span>{taxAmount.toFixed(2)} $</span>
                </div>
                
                <div className="grand-total-row">
                    <strong>Total</strong>
                    <strong>{totalToPay.toFixed(2)} $</strong>
                </div>
            </section>
            
            <div className="primary-checkout">
                <button type="button" className="primary-checkout-btn" onClick={() => void onCheckout?.()}>
                        <span className="checkout-label"><Check size={14} /> Complete order</span>
                        <span><ArrowRight size={14} /></span>
                </button>
                {(activeOrder?.status === "OPEN" || activeOrder?.status === "IN_PROGRESS") && (
                    <button
                        type="button"
                        className="cancel-order-btn"
                        onClick={() => void onCancelOrder()}
                    >
                        Cancel order
                    </button>
                )}
            </div>
        </aside>
    );
}