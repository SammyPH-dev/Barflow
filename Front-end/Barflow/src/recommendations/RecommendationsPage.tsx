import { useEffect, useState } from "react";
import { getRecommendations, getRecipeForCart } from "./recommendationsApi";
import type { RecommendationsResponse } from "./types";
import RecommendationSection from "./RecommendationSection";
import DrinkCard from "./DrinkCard";
import { OrderCart } from "../components/OrderCart";
import type { CartItem } from "../components/OrderCart";
import Sidebar from "../navigation/Sidebar";
import type { PageProps } from "../navigation/pageProps";
import "./RecommendationsPage.css";
import {getDrinkImage} from "./DrinkImages";
import margaritaImage from "../assets/margarita.png";
import negroniImage from "../assets/negroni.png";

/*
Very unclean. I will clean it up later on. But for now, it is as it is
*/

// Displays the recommendations page.
export default function RecommendationsPage({ activePage, onNavigate, accessToken }: PageProps) {

  // Store the drinks currently added to the order.
  // Start with an empty cart.
  const [items, setItems] = useState<CartItem[]>([]);

  // Store the API response. null means no response has been loaded yet.
  const [recommendations, setRecommendations] = useState<RecommendationsResponse | null>(null);

  // Store a message if the request fails.
  const [recommendationsError, setRecommendationsError] = useState<string | null>(null);

  useEffect(() => {
    // Ignore results if this component is removed before the request finishes.
    let ignore = false;

    async function loadRecommendations() {
      try {
        // Sent to the API Gateway with the token of the logged in user.
        const data = await getRecommendations(accessToken);

        if (!ignore) {
          setRecommendations(data);
        }
      } catch {
        if (!ignore) {
          setRecommendationsError("Unable to load recommendations.");
        }
      }
    }

    loadRecommendations();

    return () => {
      ignore = true;
    };
  }, [accessToken]);

  // Retrieve the drink's details and add one serving to the cart.
  async function addToCart(recipeId: number) {
    try {
      const recipe = await getRecipeForCart(recipeId, accessToken);

      // The recipe API uses numeric IDs; CartItem uses string IDs.
      const itemId = String(recipe.recipe_id);

      setItems((currentItems) => {
        // Check whether this drink is already in the cart.
        const alreadyAdded = currentItems.some(
          (item) => item.id === itemId,
        );

        if (alreadyAdded) {
          // Increase only this drink's quantity.
          return currentItems.map((item) =>
            item.id === itemId
              ? { ...item, quantity: (item.quantity ?? 0) + 1 }
              : item,
          );
        }

        // Otherwise, keep existing items and append a new cart item.
        return [
          ...currentItems,
          {
            id: itemId,
            name: recipe.name,
            description: recipe.description,
            quantity: 1,
            unitPrice: Number(recipe.base_price),
          },
        ];
      });
    } catch {
      window.alert("Unable to add this drink. Please try again.");
    }
  }

  // Update one cart item's quantity.
  // Remove the item when its quantity reaches zero.
  function updateCartQuantity(itemId: string, newQuantity: number) {
    setItems((currentItems) =>
      currentItems
        .map((item) =>
          item.id === itemId
          ? { ...item, quantity: newQuantity }
          : item,
        )
      .filter((item) => (item.quantity ?? 0) > 0),
    );
  }

  //JSX
  return (
    <div className="recommendations-layout">
      <Sidebar activePage={activePage} onNavigate={onNavigate} />

      <main className="recommendations-page">

        {recommendationsError && (
          <p role="alert">{recommendationsError}</p>
        )}

        {recommendations === null && recommendationsError === null && (
          <p>Loading recommendations...</p>
        )}

        <RecommendationSection
          title="Use Soon"
          description="Drinks made with ingredients approaching their expiry date."
        >
          {recommendations?.expiring_drinks.map((drink) => (
            <DrinkCard
              key={drink.recipe_id}
              name={drink.name}
              onAdd={() => {
                addToCart(drink.recipe_id);
                }
              }
              imageUrl={getDrinkImage(drink.image_url)}
              description={drink.reason}
              price={Number(drink.base_price)}
            />
          ))}     
        </RecommendationSection>
        <RecommendationSection
          title="Popular"
          description="The most frequently ordered drinks."
        >
          {recommendations?.popular_drinks.map((drink) => (
            <DrinkCard
              key={drink.recipe_id}
              name={drink.name}
              onAdd={() => {
                addToCart(drink.recipe_id);
                }
              }
              imageUrl={getDrinkImage(drink.image_url)}
              description={
                drink.quantity_ordered === null
                  ? "Sales quantity unavailable"
                  : `${drink.quantity_ordered} servings sold`
              }
              price={Number(drink.base_price)}
            />
          ))}
        </RecommendationSection>
        {/* Temporary examples showing every DrinkCard prop. */}
        <RecommendationSection
          title="Card Preview"
          description="Examples with images and prices."
        >
          <DrinkCard
            name="Margarita"
            description="Blanco tequila · triple sec · lime juice"
            imageUrl={margaritaImage}
            price={14}
          />

          <DrinkCard
            name="Negroni"
            description="Gin · Campari · red vermouth"
            imageUrl={negroniImage}
            price={15}
          />
        </RecommendationSection>
      </main>
      <OrderCart 
          orderNumber="ORD-001"
          openedAt="9:45 AM"
          tableName="Table 1"
          serverName="Sam"
          guestCount={2}
          taxRate={0.15}
          items={items}
          activeOrders={[]}
          onUpdateQuantity={updateCartQuantity}
      />
    </div>
  );
}