import { apiRequest } from "../services/api";
import type { RecommendationsResponse, AllDrink} from "./types";

// Request both recommendation lists from the backend, through the API Gateway.
// Throws an ApiError (with the server's message) if the request fails.
export async function getRecommendations(accessToken: string): Promise<RecommendationsResponse> {
  return apiRequest<RecommendationsResponse>("/api/v1/recommendations/drinks", accessToken);
}

// The recipe fields we need to create a cart item.
export type CartRecipe = {
  recipe_id: number;
  name: string;
  description: string;
  base_price: string;
};

// Retrieve one recipe, including its base price, through the gateway.
export async function getRecipeForCart(
  recipeId: number,
  accessToken: string,
): Promise<CartRecipe> {
  return apiRequest<CartRecipe>(
    `/api/v1/recipes/${recipeId}`,
    accessToken,
  );
}

//Retireve all recipes
export async function getAllRecipes(accessToken: string): Promise<AllDrink[]>{
  return apiRequest<AllDrink[]>(
    `/api/v1/recommendations/available`,
    accessToken,
  );
}
