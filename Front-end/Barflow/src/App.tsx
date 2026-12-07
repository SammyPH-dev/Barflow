import { useState } from 'react'
import Header from './Header'
import LoginCard from './components/LoginCard/LoginCard'
import ProfileSelection from './components/ProfileSelection/ProfileSelection'
import RecommendationsPage from './recommendations/RecommendationsPage'
import InventoryPage from './inventory/InventoryPage'
import BillsPage from './bills/BillsPage'
import DiscountsPage from './discounts/DiscountsPage'
import ActivityPage from './activity/ActivityPage'
import type { SidebarPage } from './navigation/Sidebar'
import { clearRole } from './services/permissions'
import './App.css'

export default function App() {
  // Temporary screen navigation only; this is not authentication.
  // While building, you can start with useState(true) to skip the login screen.
  const [accessToken, setAccessToken] = useState<string | null>(null)
  const isConnected = accessToken !== null
  const [page, setPage] = useState<SidebarPage>('Sales')
  const [username, setUsername] = useState('')
  const [connectedUsername, setConnectedUsername] = useState('')
  // Recipe chosen with the Discount button of the Inventory page: preselected on the Discounts page
  const [discountRecipeId, setDiscountRecipeId] = useState<number | null>(null)

// this function handles the connection of the user
// it takes the access token and the username as parameters
// it sets the access token and the connected username in the state
// it will be called when the user successfully logs in
// it will be passed as a prop to the LoginCard component

  function handleConnect(accessToken: string, name: string) {
    setAccessToken(accessToken)
    setConnectedUsername(name)
  }

// this function handles the disconnection of the user
// it sets the access token and the connected username to null and empty string respectively
// it will be called when the user clicks on the disconnect button in the header
// it will be passed as a prop to the Header component

  function handleDisconnect() {
    clearRole()
    setAccessToken(null)
    setConnectedUsername('')
    setUsername('')
    setDiscountRecipeId(null)
    setPage('Sales')
  }

  // Sidebar navigation: a page opened this way never has a preselected recipe
  function navigate(newPage: SidebarPage) {
    setDiscountRecipeId(null)
    setPage(newPage)
  }

  // Discount button of a recipe (Inventory page): opens the Discounts page with that recipe selected
  function openDiscountFor(recipeId: number) {
    setDiscountRecipeId(recipeId)
    setPage('Discounts')
  }


  // Picks the page to show. Every page gets the current page and the function to change it
  // (passed to its own Sidebar), and the token it sends to the API Gateway with each request.
  function renderPage(token: string) {
    switch (page) {
      case 'Sales':
        return <RecommendationsPage activePage={page} onNavigate={navigate} accessToken={token}/>
      case 'Bills':
        return <BillsPage activePage={page} onNavigate={navigate} accessToken={token}/>
      case 'Inventory':
        return <InventoryPage activePage={page} onNavigate={navigate} accessToken={token} onDiscountRecipe={openDiscountFor}/>
      case 'Discounts':
        return <DiscountsPage activePage={page} onNavigate={navigate} accessToken={token} preselectedRecipeId={discountRecipeId}/>
      case 'Activity':
        return <ActivityPage activePage={page} onNavigate={navigate} accessToken={token}/>
    }
  }

  // this const determines the header label based on the connection status and the current page
  // if the user is not connected, it shows 'Login'
  // the header takes the page as a prop and displays it in the header
  // the header also takes the isConnected, username and onDisconnect as props and displays the username and a disconnect button if the user is connected

  const headerLabel = !isConnected ? 'Login' : page === 'Sales' ? 'Recommendations' : page

  return (
    <div className="app-shell">
      <Header page={headerLabel}
        isConnected={isConnected}
        username={connectedUsername}
        onDisconnect={handleDisconnect}/>
      {accessToken !== null ? (
        renderPage(accessToken)
      ) : (
        <main className="app-main">
          <ProfileSelection onSelectProfile={setUsername} />
          <LoginCard 
            username={username}
            onUsernameChange={setUsername}
            onConnect={handleConnect}
          />
        </main>
      )}
    </div>
  )
}
