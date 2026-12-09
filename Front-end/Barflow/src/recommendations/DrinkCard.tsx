import { useState } from "react";
import DrinkDetails from "./DrinkDetails";
import type { DrinkCardProps } from "./types";
import "./DrinkCard.css";

/**
 * Displays a card describing one drink.
 */
export default function DrinkCard({
  name,
  description,
  imageUrl,
  price,
  onAdd,
  is_available = true
}: DrinkCardProps) {
  const [isSelected, setIsSelected] = useState(false);

  function openDetails() {
    setIsSelected(true);
  }

  function closeDetails() {
    setIsSelected(false);
  }

  return (
    <article
      className={`drink-card${!is_available ? " drink-card--unavailable" : ""}`}
    >
      {imageUrl && (
        <img
          className="drink-card-image"
          src={imageUrl}
          alt={name}
        />
      )}

      <h2>{name}</h2>
      <p className="drink-card-description">{description}</p>

      {price !== undefined && <p>{price} $</p>}
      {/* Show the add button only when the parent provides an onAdd function. */}
      <div className="drink-card-actions">
        {imageUrl && (
          <button type="button" onClick={openDetails}>
            View details
          </button>
        )}

        {onAdd && (
          <button
            className="drink-card-add"
            type="button"
            disabled={!is_available}
            onClick={onAdd}
            aria-label={`Add ${name} to the order`}
          >
            +
          </button>
        )}
      </div>
      {isSelected && imageUrl && (
        <DrinkDetails
          name={name}
          description={description}
          imageUrl={imageUrl}
          onClose={closeDetails}
        />
      )}
    </article>
  );
}

