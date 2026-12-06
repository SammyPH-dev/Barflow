// The role of the logged in user ("manager" or "employee"), kept in the browser's session storage.

// Called by the login, with the role sent by the login service
export function saveRole(role: string) {
    sessionStorage.setItem("role", role)
}

// Called by the logout
export function clearRole() {
    sessionStorage.removeItem("role")
}

// True if the logged in user is a manager
export function isManager(): boolean {
    return sessionStorage.getItem("role") === "manager"
}

// Pages that only a manager can open
const managerOnlyPages = ["Inventory", "Discounts"]

// True if the logged in user can open this page
export function canAccessPage(page: string): boolean {
    return isManager() || !managerOnlyPages.includes(page)
}
