import type { SidebarProps } from "./Sidebar"

// Props every page receives from App: the sidebar navigation, and the token of the logged in user
// (sent to the API Gateway with each request, see services/api.ts)
export type PageProps = SidebarProps & {
    accessToken: string
}
