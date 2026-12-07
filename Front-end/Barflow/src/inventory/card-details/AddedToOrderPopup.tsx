import DetailsPopup from "./DetailsPopup"
import type { InventoryItem } from "../types"

type AddedToOrderPopupProps = {
    item: InventoryItem
    onClose: () => void
}


// Small popup confirming that a "+" added 1 of an ingredient to the supplier order
export default function AddedToOrderPopup({ item, onClose }: AddedToOrderPopupProps) {
    return (
        <DetailsPopup label="Added to the supplier order" className="details-popup--small" onClose={onClose}>
            <div className="details__body">
                <h4 className="details__name">Added to the supplier order</h4>
                <p className="details__message">
                    1 {item.name} was added to the supplier order. You can see it in the Reorder stock tab.
                </p>

                <div className="details__actions details__actions--end">
                    <button type="button" className="details__button" autoFocus onClick={onClose}>
                        Ok
                    </button>
                </div>
            </div>
        </DetailsPopup>
    )
}
