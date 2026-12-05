import { useEffect, useState } from "react";
import type { CartItem, ActiveTableOrder } from "../components/OrderCart";
import { Tables } from "./types";
import { getRecommendations, getRecipeForCart, getAllRecipes } from "./recommendationsApi";
import type { RecommendationsResponse, AllDrink } from "./types";
import RecommendationSection from "./RecommendationSection";
import DrinkCard from "./DrinkCard";
import { OrderCart } from "../components/OrderCart";
import Sidebar from "../navigation/Sidebar";
import type { PageProps } from "../navigation/pageProps";
import "./RecommendationsPage.css";
import TableSelection from "./TableSelection";
import {getDrinkImage} from "./DrinkImages";

/*
Very unclean. I will clean it up later on. But for now, it is as it is
*/

// Displays the recommendations page.
export default function RecommendationsPage({ activePage, onNavigate, accessToken }: PageProps) {


  // Each table has its own list of drinks.
  const [cartsByTable, setCartsByTable] = useState<Record<string, CartItem[]>>({});

  // The table associated with the current cart.
  // null means the user has not selected a table yet.
  const [selectedTable, setSelectedTable] = useState<string | null>(null);

  // Display the cart belonging to the selected table.
  const items = selectedTable === null ? [] : cartsByTable[selectedTable] ?? [];

  // Remember which drink was clicked while waiting for table selection.
  const [pendingRecipeId, setPendingRecipeId] = useState<number | null>(null);

  // Store the API response. null means no response has been loaded yet.
  const [recommendations, setRecommendations] = useState<RecommendationsResponse | null>(null);

  // Store a message if the request fails.
  const [recommendationsError, setRecommendationsError] = useState<string | null>(null);

  // Store all recipes
  const [recipes, setRecipes] = useState<AllDrink[] | null>(null);

  // Build the dropdown entries using each table's current cart.
  const tableOrders: ActiveTableOrder[] = Object.values(Tables).map(
    (table) => ({
      orderNumber: table,
      tableName: table,
      openedAt: "",
      serverName: "",
      guestCount: 0,
      taxRate: 0.15,
      items: cartsByTable[table] ?? [],
    }),
  );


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

    // Get all recipes
    async function fetchAllRecipes(){
      try{
        const data = await getAllRecipes(accessToken);
        console.log("fetchAllRecipes result:", data);
        setRecipes(data)
      }catch{
        console.log("Can't load recipes")
      }
    }

    loadRecommendations();
    fetchAllRecipes();

    return () => {
      ignore = true;
    };
  }, [accessToken]);

  // Retrieve the drink's details and add one serving to the cart.
  async function addToCart(recipeId: number, table: string | null = selectedTable) {
    //Check to see if a table has been selected
    if (table === null) {
      setPendingRecipeId(recipeId);
      return;
    }
    try {
      const recipe = await getRecipeForCart(recipeId, accessToken);

      // The recipe API uses numeric IDs; CartItem uses string IDs.
      const itemId = String(recipe.recipe_id);

  setCartsByTable((currentCarts) => {
  // Retrieve this table's cart, or start with an empty one.
    const tableItems = currentCarts[table] ?? [];

    const alreadyAdded = tableItems.some(
      (item) => item.id === itemId,
    );

    const updatedItems = alreadyAdded
      ? tableItems.map((item) =>
          item.id === itemId
            ? { ...item, quantity: (item.quantity ?? 0) + 1 }
              : item,
          )
          : [
              ...tableItems,
              {
                id: itemId,
                name: recipe.name,
                description: recipe.description,
                quantity: 1,
                unitPrice: Number(recipe.base_price),
              },
            ];

        // Preserve every other table and update only this one.
        return {
          ...currentCarts,
          [table]: updatedItems,
        };
      });
      } catch {
        window.alert("Unable to add this drink. Please try again.");
      }
  }

  function updateCartQuantity(itemId: string, newQuantity: number) {
    const table = selectedTable;

    if (table === null) {
      return;
    }

    setCartsByTable((currentCarts) => ({
      ...currentCarts,
      [table]: (currentCarts[table] ?? [])
        .map((item) =>
          item.id === itemId
            ? { ...item, quantity: newQuantity }
            : item,
        )
        .filter((item) => (item.quantity ?? 0) > 0),
    }));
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
        <RecommendationSection
          title="All drinks"
          description="all the recipes known for this fine establishement"
          >
          {recipes?.map((drink) => (
            <DrinkCard
              key={drink.recipe_id}
              name={drink.name}
              onAdd={() => {
                  addToCart(drink.recipe_id);
                }
              }
              imageUrl={getDrinkImage(drink.image_url)}
              description={drink.description}
              price={Number(drink.base_price)}
              is_available={drink.is_available}
            >
            </DrinkCard>
          ))
          }
        </RecommendationSection>
      </main>
      {pendingRecipeId !== null && (
      <TableSelection
        onSelect={(table) => {
          const recipeId = pendingRecipeId;

          setSelectedTable(table);
          setPendingRecipeId(null);

          if (recipeId !== null) {
            void addToCart(recipeId, table);
          }
        }}
        onClose={() => {
          setPendingRecipeId(null);
        }}
      />
      )}
      <OrderCart 
          orderNumber={selectedTable ?? ""}
          openedAt="9:45 AM"
          tableName={selectedTable ?? "Select a table"}
          serverName="Sam"
          guestCount={2}
          taxRate={0.15}
          items={items}
          activeOrders={tableOrders}
          onSelectedTable={(order) => {
            setSelectedTable(order.tableName);
          }}
          onUpdateQuantity={updateCartQuantity}
      />
    </div>
  );
}