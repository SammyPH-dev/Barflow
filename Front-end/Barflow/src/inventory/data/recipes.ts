import { apiRequest } from "../../services/api";
import type { Recipe } from "../types"

const RECIPE_URL = "/api/v1/recipes";

// Adjust the glob path to match where your recipe images live (e.g. "../assets/*.png" or "../assets/recipes/*")
const assetModules = import.meta.glob<string>("../../assets/*", {
    eager: true,
    import: "default",
});

// Map "filename.png" -> resolved Vite asset URL
const assetByFilename = new Map<string, string>();
for (const [path, url] of Object.entries(assetModules)) {
    const filename = path.split("/").pop();
    if (filename) {
        assetByFilename.set(filename, url);
    }
}

function resolveRecipeImageUrl(imageName: string | null): string {
    if (!imageName) return "";
    if (imageName.startsWith("http://") || imageName.startsWith("https://")) {
        return imageName;
    }
    const cleanName = imageName.split("/").pop() ?? "";
    return assetByFilename.get(cleanName) ?? "";
}

type RecipeResponseDto = {
    recipe_id: number;
    name: string;
    description: string;
    image_url: string | null;
    base_price: string | number; // FastAPI serializes Decimal as string or number in JSON
    discount_cents?: number;
};

function toCents(amount: string | number): number {
    return Math.round(Number(amount) * 100);
}

function mapRecipe(item: RecipeResponseDto): Recipe {
    return {
        id: item.recipe_id,
        name: item.name,
        description: item.description,
        imageUrl: resolveRecipeImageUrl(item.image_url),
        priceCents: toCents(item.base_price),
        discountCents: item.discount_cents ?? 0,
    };
}


export async function getRecipes(accessToken: string): Promise<Recipe[]>{
    const data = await apiRequest<RecipeResponseDto[]>(RECIPE_URL, accessToken);
    console.log("Matched Vite assets:", Object.keys(assetModules));
    console.log("testing the thingy")
    console.log("API image_url values:", data.map((item) => item.image_url));
    return data.map(mapRecipe);
}


/*
import margarita from "../../assets/margarita.png"
import negroni from "../../assets/negroni.png"
import oldFashioned from "../../assets/old_fashion.png"
import paloma from "../../assets/paloma.png"
import espressoMartini from "../../assets/espresso_martini.png"
import lagerMaison from "../../assets/lager_maison.png"
import type { Recipe } from "../types"

// TODO: replace with a call to the recipe service (prices) and the discount service, through the API Gateway, when they exist.
export const recipes: Recipe[] = [
    { id: 1, name: "Old Fashioned", description: "Bourbon · bitters · cane sugar", imageUrl: oldFashioned, priceCents: 1500, discountCents: 0 },
    { id: 2, name: "Margarita", description: "Blanco tequila · lime · agave", imageUrl: margarita, priceCents: 1400, discountCents: 400 },
    { id: 3, name: "Espresso Martini", description: "Vodka · coffee liqueur · espresso", imageUrl: espressoMartini, priceCents: 1600, discountCents: 0 },
    { id: 4, name: "Negroni", description: "Gin · Campari · sweet vermouth", imageUrl: negroni, priceCents: 1500, discountCents: 0 },
    { id: 5, name: "House lager", description: "Draft · 16 oz · 4.8% ABV", imageUrl: lagerMaison, priceCents: 800, discountCents: 0 },
    { id: 6, name: "Paloma", description: "Tequila · grapefruit · soda water", imageUrl: paloma, priceCents: 1300, discountCents: 0 },
]
*/
