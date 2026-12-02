import margarita from "../assets/margarita.png";
import mojito from "../assets/Mojito.png";
import ginTonic from "../assets/Gin-tonic.png";
import vodkaCranberry from "../assets/Cranberry-vodka.png";

// Connect each filename stored in the database to its imported image.
const drinkImages: Record<string, string> = {
  "margarita.png": margarita,
  "Mojito.png": mojito,
  "Gin-tonic.png": ginTonic,
  "Cranberry-vodka.png": vodkaCranberry,
};

export function getDrinkImage(
  imageReference: string | null,
): string | undefined {
  // A missing image should not prevent the card from displaying.
  if (!imageReference) {
    return undefined;
  }

  return drinkImages[imageReference];
}