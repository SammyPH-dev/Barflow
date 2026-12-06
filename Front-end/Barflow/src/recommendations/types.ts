//Props for cards
export type DrinkCardProps = {
  name: string;
  description: string;
  imageUrl?: string;
  price?: number;
  onAdd?: () => void;
  is_available?: boolean
};

// Props for when clicking on a card (the popup)
export type DrinkDetailsProps = {
  name: string;
  description: string;
  onClose: () => void;
  imageUrl: string;
};

// One recommendation based on ingredient expiry.
export type ExpiringDrink = {
  recipe_id: number;
  name: string;
  reason: string;
  image_url: string | null;
  base_price: string;
};

// One recommendation based on sales.
export type PopularDrink = {
  recipe_id: number;
  name: string;
  quantity_ordered: number | null;
  image_url: string | null;
  base_price: string;
};

// A simple drink
export type AllDrink = {
  recipe_id: number;
  name: string;
  description: string;
  image_url: string | null;
  base_price: string;
  is_available: boolean;
};

// The complete response from GET /api/v1/recommendations/drinks.
export type RecommendationsResponse = {
  expiring_drinks: ExpiringDrink[];
  popular_drinks: PopularDrink[];
};

//Table enum
export const Tables = {
  Table1: "Table 1",
  Table2: "Table 2",
  Table3: "Table 3",
  Table4: "Table 4",
}