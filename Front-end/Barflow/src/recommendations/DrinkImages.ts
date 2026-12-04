import margarita from "../assets/margarita.png";
import mojito from "../assets/Mojito.svg";
import ginTonic from "../assets/Gin_tonic.svg";
import vodkaCranberry from "../assets/vodka_cranberry.svg";
// import espresso_martini from "../assets/espresso_martini.png";
// import lager_maison from "../assets/lager_maison.png";
// import negroni from "../assets/negroni.png";
// import old_fashioned from "../assets/old_fashioned.png";
// import paloma from "../assets/paloma.png";

// Connect each filename stored in the database to its imported image.
const drinkImages: Record<string, string> = {
  "margarita.png": margarita,
  "Mojito.svg": mojito,
  "Gin_tonic.svg": ginTonic,
  "vodka_cranberry.svg": vodkaCranberry,
  // "espresso_martini.png": espresso_martini,
  // "lager_maison.png": lager_maison,
  // "negroni.png": negroni,
  // "old_fashioned.png": old_fashioned,
  // "paloma.png": paloma,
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