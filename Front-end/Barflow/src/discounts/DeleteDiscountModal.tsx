import { useEffect, useRef } from "react";
import type { DiscountResponse } from "./types";

type DeleteDiscountModalProps = {
    discount: DiscountResponse;
    onCancel: () => void;
    onConfirm: () => void;
};

export default function DeleteDiscountModal({
    discount,
    onCancel,
    onConfirm,
}: DeleteDiscountModalProps) {
    const dialogRef = useRef<HTMLDialogElement>(null);

    useEffect(() => {
        const dialog = dialogRef.current;
        if (!dialog) return;
        dialog.showModal();
        return () => dialog.close();
    }, []);

    return (
        <dialog
            ref={dialogRef}
            className="discount-modal discount-modal--confirm"
            aria-labelledby="delete-discount-title"
            aria-describedby="delete-discount-message"
            onCancel={(event) => {
                event.preventDefault();
                onCancel();
            }}
        >
            <h3 id="delete-discount-title">Delete discount?</h3>
            <p id="delete-discount-message">
                Delete discount "{discount.promo_code}"? This cannot be undone.
            </p>
            <div className="discount-modal__actions">
                <button type="button" onClick={onCancel} autoFocus>
                    Cancel
                </button>
                <button type="button" className="discount-modal__delete" onClick={onConfirm}>
                    Delete
                </button>
            </div>
        </dialog>
    );
}
