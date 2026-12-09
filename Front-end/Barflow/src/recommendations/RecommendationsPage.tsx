import { useEffect, useRef, useState } from "react";
import {
  addOrderItem,
  cancelOrder,
  completeOrder,
  createOrder,
  deleteOrderItem,
  getAllRecipes,
  getOrder,
  getRecipeForCart,
  getRecommendations,
  mergeStockItems,
  recipeStockItems,
  updateOrderItem,
  useOrders,
} from "./recommendationsApi";
import { deductStock, returnStock } from "../inventory/inventoryApi";
import type { CartItem } from "../components/OrderCart";
import type { AllDrink, RecommendationsResponse } from "./types";
import RecommendationSection from "./RecommendationSection";
import DrinkCard from "./DrinkCard";
import { OrderCart } from "../components/OrderCart";
import Sidebar from "../navigation/Sidebar";
import type { PageProps } from "../navigation/pageProps";
import "./RecommendationsPage.css";
import TableSelection from "./TableSelection";
import {getDrinkImage} from "./DrinkImages";
import type { OrderSummary } from "../services/orderTypes";
import { SALES_TAX_PERCENT } from "../inventory/utils/tax";

/*
Very unclean. I will clean it up later on. But for now, it is as it is
*/

// Displays the recommendations page.
export default function RecommendationsPage({ activePage, onNavigate, accessToken }: PageProps) {

  const [selectedOrder, setSelectedOrder] = useState<OrderSummary | null>(null);
  const { orders, ordersError, reloadOrders } = useOrders(accessToken);
  const [newOrderError, setNewOrderError] = useState<string | null>(null);
  const [cartError, setCartError] = useState<string | null>(null);
  const [checkoutMessage, setCheckoutMessage] = useState<string | null>(null);
  const orderLoadRequest = useRef(0);
  const [items, setItems] = useState<CartItem[]>([]);
  const [isTableSelectionOpen, setIsTableSelectionOpen] = useState(false);
  const [pendingRecipeId, setPendingRecipeId] = useState<number | null>(null);

  // Store the API response. null means no response has been loaded yet.
  const [recommendations, setRecommendations] = useState<RecommendationsResponse | null>(null);

  // Store a message if the request fails.
  const [recommendationsError, setRecommendationsError] = useState<string | null>(null);

  // Store all recipes
  const [recipes, setRecipes] = useState<AllDrink[] | null>(null);

  // Increasing this number tells React to fetch fresh drink data.
  const [refreshVersion, setRefreshVersion] = useState(0);

  useEffect(() => {
    // Ignore results if this component is removed before the request finishes.
    let ignore = false;

    async function loadRecommendations() {
      try {
        // Sent to the API Gateway with the token of the logged in user.
        const data = await getRecommendations(accessToken);

        if (!ignore) {
          setRecommendations(data);
          setRecommendationsError(null);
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
        if (!ignore) {
          setRecipes(data);
        }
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
  }, [accessToken, refreshVersion]);

  async function handleSelectOrder(
    order: OrderSummary,
  ): Promise<CartItem[] | null> {
    const requestId = ++orderLoadRequest.current;
    setSelectedOrder(order);
    setItems([]);
    setCartError(null);

    try {
      const savedOrder = await getOrder(accessToken, order.id);
      const recipeIds = [...new Set(savedOrder.items.map((item) => item.recipes_id))];
      const recipes = await Promise.all(
        recipeIds.map((recipeId) => getRecipeForCart(recipeId, accessToken)),
      );
      const recipesById = new Map(recipes.map((recipe) => [recipe.recipe_id, recipe]));
      const loadedItems = savedOrder.items.map((item) => {
        const recipe = recipesById.get(item.recipes_id);
        if (!recipe) {
          throw new Error(`Recipe ${item.recipes_id} could not be loaded.`);
        }

        return {
          id: item.id,
          recipeId: item.recipes_id,
          name: recipe.name,
          description: recipe.description,
          quantity: item.quantity,
          unitPrice: Number(item.unit_price),
          modifiers: item.special_instructions ?? undefined,
        };
      });

      if (requestId === orderLoadRequest.current) {
        setSelectedOrder(savedOrder);
        setItems(loadedItems);
        return loadedItems;
      }
      return null;
    } catch (error) {
      if (requestId === orderLoadRequest.current) {
        setCartError(
          error instanceof Error ? error.message : "Unable to load order items.",
        );
      }
      return null;
    }
  }

  async function refreshSelectedOrder(orderId: number) {
    const activeOrders = await reloadOrders();
    const refreshedOrder = activeOrders?.find((order) => order.id === orderId);
    if (refreshedOrder) {
      setSelectedOrder((currentOrder) =>
        currentOrder?.id === orderId ? refreshedOrder : currentOrder,
      );
    }
  }

  async function addRecipeToOrder(
    order: OrderSummary,
    recipeId: number,
    currentItems: CartItem[],
  ) {
    const requestId = orderLoadRequest.current;
    const orderId = order.id;
    try {
      setCartError(null);
      const recipe = await getRecipeForCart(recipeId, accessToken);
      const existingItem = currentItems.find(
        (item) => item.recipeId === recipe.recipe_id,
      );
      // checked before the deduction, so no stock is taken for a drink that will be refused
      if (existingItem && existingItem.quantity >= 50) {
        setCartError("A drink cannot have more than 50 servings on one order.");
        return;
      }

      // the ingredients of 1 serving are taken out of the inventory before the item is saved
      const stockItems = recipeStockItems(recipe, 1);
      if (stockItems.length > 0) {
        const deduction = await deductStock(accessToken, orderId, stockItems);
        // not enough stock: nothing was deducted and the drink is not added
        if (!deduction.success) {
          setCartError(`Not enough stock to add ${recipe.name}.`);
          return;
        }
      }

      // saves the drink in the order service: +1 on its line, or a new line
      let updatedItems: CartItem[];
      try {
        if (existingItem) {
          const updatedItem = await updateOrderItem(
            accessToken,
            existingItem.id,
            existingItem.quantity + 1,
          );
          updatedItems = currentItems.map((item) =>
            item.id === updatedItem.id
              ? { ...item, quantity: updatedItem.quantity }
              : item,
          );
        } else {
          const savedItem = await addOrderItem(accessToken, orderId, recipe.recipe_id);
          updatedItems = [
            ...currentItems,
            {
              id: savedItem.id,
              recipeId: savedItem.recipes_id,
              name: recipe.name,
              description: recipe.description,
              quantity: savedItem.quantity,
              unitPrice: Number(savedItem.unit_price),
              modifiers: savedItem.special_instructions ?? undefined,
            },
          ];
        }
      } catch (error) {
        // the item was not saved: its ingredients go back to the inventory
        if (stockItems.length > 0) {
          await returnStock(accessToken, orderId, stockItems).catch(() => undefined);
        }
        throw error;
      }

      if (requestId === orderLoadRequest.current) {
        setItems(updatedItems);
        setSelectedOrder((currentOrder) =>
          currentOrder?.id === orderId && currentOrder.status === "OPEN"
            ? { ...currentOrder, status: "IN_PROGRESS" }
            : currentOrder,
        );
      }
      await refreshSelectedOrder(orderId);
    } catch (error) {
      if (requestId === orderLoadRequest.current) {
        setCartError(
          error instanceof Error ? error.message : "Unable to save this drink.",
        );
      }
    }
  }

  async function addToCart(recipeId: number) {
    if (!selectedOrder) {
      setPendingRecipeId(recipeId);
      setIsTableSelectionOpen(true);
      return;
    }

    await addRecipeToOrder(selectedOrder, recipeId, items);
  }

  function handleCreateOrder() {
    setPendingRecipeId(null);
    setNewOrderError(null);
    setCartError(null);
    setIsTableSelectionOpen(true);
  }

  async function handleSelectTable(tableNumber: string) {
    const recipeId = pendingRecipeId;
    setIsTableSelectionOpen(false);
    setPendingRecipeId(null);

    if (recipeId !== null) {
      const existingOrder = orders.find(
        (order) => order.table_number === tableNumber,
      );
      if (existingOrder) {
        const loadedItems = await handleSelectOrder(existingOrder);
        if (loadedItems !== null) {
          await addRecipeToOrder(existingOrder, recipeId, loadedItems);
        }
        return;
      }
    }

    try {
      setNewOrderError(null);
      setCartError(null);
      const requestId = ++orderLoadRequest.current;
      const order = await createOrder(accessToken, tableNumber);
      if (requestId === orderLoadRequest.current) {
        setItems([]);
        setSelectedOrder(order);
        if (recipeId !== null) {
          await addRecipeToOrder(order, recipeId, []);
        } else {
          await refreshSelectedOrder(order.id);
        }
      }
    } catch (error) {
      setNewOrderError(
        error instanceof Error ? error.message : "Unable to create order.",
      );
    }
  }

  // Update one cart item's quantity, removing it when its quantity reaches zero.
  async function updateCartQuantity(itemId: number, newQuantity: number) {
    const orderId = selectedOrder?.id;
    const item = items.find((cartItem) => cartItem.id === itemId);
    if (orderId === undefined || !item) return;

    try {
      setCartError(null);
      if (newQuantity > 50) {
        setCartError("A drink cannot have more than 50 servings on one order.");
        return;
      }

      // "+" = servings to take out of the inventory, "-" = servings to give back
      const change = Math.max(newQuantity, 0) - item.quantity;
      if (change === 0) return;
      // the recipe gives the ingredients and quantities of 1 serving
      const recipe = await getRecipeForCart(item.recipeId, accessToken);
      const stockItems = recipeStockItems(recipe, Math.abs(change));

      if (change > 0 && stockItems.length > 0) {
        const deduction = await deductStock(accessToken, orderId, stockItems);
        // not enough stock: nothing was deducted and the quantity stays the same
        if (!deduction.success) {
          setCartError(`Not enough stock to add ${item.name}.`);
          return;
        }
      }

      // saves the new quantity in the order service (0 = the line is removed)
      try {
        if (newQuantity <= 0) {
          const deleted = await deleteOrderItem(accessToken, itemId);
          if (!deleted) {
            throw new Error("The drink could not be removed from the order.");
          }
          if (selectedOrder?.id === orderId) {
            setItems((currentItems) =>
              currentItems.filter((cartItem) => cartItem.id !== itemId),
            );
          }
        } else {
          const updatedItem = await updateOrderItem(accessToken, itemId, newQuantity);
          if (selectedOrder?.id === orderId) {
            setItems((currentItems) =>
              currentItems.map((cartItem) =>
                cartItem.id === updatedItem.id
                  ? { ...cartItem, quantity: updatedItem.quantity }
                  : cartItem,
              ),
            );
          }
        }
      } catch (error) {
        // the order was not changed: the servings taken out go back to the inventory
        if (change > 0 && stockItems.length > 0) {
          await returnStock(accessToken, orderId, stockItems).catch(() => undefined);
        }
        throw error;
      }

      // the servings removed go back to the inventory once the order is updated
      if (change < 0 && stockItems.length > 0) {
        await returnStock(accessToken, orderId, stockItems);
      }
      await refreshSelectedOrder(orderId);
    } catch (error) {
      if (selectedOrder?.id === orderId) {
        setCartError(
          error instanceof Error ? error.message : "Unable to update the order.",
        );
      }
    }
  }

  async function handleCheckout() {
    if (!selectedOrder) {
      setCartError("Select an order before completing checkout.");
      return;
    }
    if (items.length === 0) {
      setCartError("Add at least one drink before completing the order.");
      return;
    }

    const orderId = selectedOrder.id;
    try {
      setCartError(null);
      setCheckoutMessage(null);
      const completedOrder = await completeOrder(accessToken, orderId);

      // The order was saved successfully; refresh recommendations and availability.
      setRefreshVersion((currentVersion) => currentVersion + 1);
      
      await reloadOrders();

      if (selectedOrder?.id === orderId) {
        setSelectedOrder(null);
        setItems([]);
      }
      setCheckoutMessage(
        `Order ORD-${completedOrder.id} marked completed. No payment was processed.`,
      );
    } catch (error) {
      if (selectedOrder?.id === orderId) {
        setCartError(
          error instanceof Error ? error.message : "Unable to complete the order.",
        );
      }
    }
  }

  async function handleCancelOrder() {
    if (!selectedOrder) {
      setCartError("Select an order before cancelling.");
      return;
    }

    const orderId = selectedOrder.id;
    if (!window.confirm(`Cancel order ORD-${orderId}? This cannot be undone.`)) {
      return;
    }

    try {
      setCartError(null);
      setCheckoutMessage(null);
      const cancelledOrder = await cancelOrder(accessToken, orderId);

      // everything the order still holds goes back to the inventory
      const orderRecipes = await Promise.all(
        items.map((item) => getRecipeForCart(item.recipeId, accessToken)),
      );
      // one request for the whole order: the same ingredient in several drinks is added up
      const stockItems = mergeStockItems(
        items.map((item, index) => recipeStockItems(orderRecipes[index], item.quantity)),
      );
      if (stockItems.length > 0) {
        await returnStock(accessToken, orderId, stockItems);
      }

      await reloadOrders();

      if (selectedOrder?.id === orderId) {
        setSelectedOrder(null);
        setItems([]);
      }
      setCheckoutMessage(`Order ORD-${cancelledOrder.id} cancelled.`);
    } catch (error) {
      if (selectedOrder?.id === orderId) {
        setCartError(
          error instanceof Error ? error.message : "Unable to cancel the order.",
        );
      }
    }
  }

  //JSX
  return (
    <div className="recommendations-layout">
      <Sidebar activePage={activePage} onNavigate={onNavigate} />

      <main className="recommendations-page">

        {recommendationsError && (
          <p role="alert">{recommendationsError}</p>
        )}

        {ordersError && (
          <p role="alert">{ordersError}</p>
        )}

        {newOrderError && <p role="alert">{newOrderError}</p>}
        {cartError && <p role="alert">{cartError}</p>}
        {checkoutMessage && <p role="status">{checkoutMessage}</p>}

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
      {isTableSelectionOpen && (
        <TableSelection
          onSelect={(table) => void handleSelectTable(table)}
          onClose={() => {
            setIsTableSelectionOpen(false);
            setPendingRecipeId(null);
          }}
        />
      )}
      <OrderCart
        selectedOrder={selectedOrder}
        activeOrders={orders}
        onSelectOrder={(order) => {
          void handleSelectOrder(order);
        }}
        taxRate={SALES_TAX_PERCENT / 100}
        items={items}
        onUpdateQuantity={updateCartQuantity}
        onCheckout={handleCheckout}
        onCancelOrder={handleCancelOrder}
        onCreateOrder={handleCreateOrder}
      />
    </div>
  );
}