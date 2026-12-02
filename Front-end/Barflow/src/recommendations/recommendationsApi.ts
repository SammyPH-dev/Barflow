import { apiRequest } from "../services/api";
import type { RecommendationsResponse } from "./types";

// Request both recommendation lists from the backend, through the API Gateway.
// Throws an ApiError (with the server's message) if the request fails.
export async function getRecommendations(accessToken: string): Promise<RecommendationsResponse> {
  return apiRequest<RecommendationsResponse>("/api/v1/recommendations/drinks", accessToken);
}
