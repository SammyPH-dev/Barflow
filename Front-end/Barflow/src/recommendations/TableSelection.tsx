import "./TableSelection.css";
import { useEffect, useRef } from "react";

type TableSelectionProps = {
  onSelect: (table: string) => void;
  onClose: () => void;
};

// Displays the table choices.
// RecommendationsPage decides what happens when a table is selected.
export default function TableSelection({
  onSelect,
  onClose,
}: TableSelectionProps) {
    // Holds a reference to the actual HTML dialog element.
    const dialogRef = useRef<HTMLDialogElement>(null);

    // Open the dialog when this component appears.
    useEffect(() => {
    const dialog = dialogRef.current;

    if (dialog && !dialog.open) {
        dialog.showModal();
    }

    // Close it when this component is removed.
    return () => {
        dialog?.close();
    };
    }, []);
  return (
    <dialog
        ref={dialogRef}
        className="table-menu"
        aria-label="Select a table"
        onCancel={(event) => {
            event.preventDefault();
            onClose();
        }}
    >
      <h2>Select a table</h2>

      <button type="button" onClick={() => onSelect("Table 1")}>
        Table 1
      </button>

      <button type="button" onClick={() => onSelect("Table 2")}>
        Table 2
      </button>

      <button type="button" onClick={() => onSelect("Table 3")}>
        Table 3
      </button>

      <button type="button" onClick={() => onSelect("Table 4")}>
        Table 4
      </button>

      <button type="button" onClick={onClose}>
        Cancel
      </button>
    </dialog>
  );
}