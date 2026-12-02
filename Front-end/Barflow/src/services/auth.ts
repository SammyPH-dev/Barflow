// this is the type loginresponse
// it declares that the loginresponse should contain an access_token, email, name and role
// token for authentication,
// email will be used to identify the user,
// name will be used to display the user's name in the UI,
// role will be used to determine the user's permissions and access level

export type LoginResponse = {
  access_token: string
  email: string
  name: string
  role: string
}
// this is the type recentuser
// it declares that the recentuser should contain an email, name and last_connected_at
// email will be used to identify the user,
// name will be used to display the user's name in the UI,
// last_connected_at will be used to determine when the user last connected to the system. it will be used to show the 
// last 4 connected users in the login screen

export type RecentUser = {
  email: string
  name: string
  last_connected_at: string
}
// this is the type recentusersresponse
// it declares that the recentusersresponse should contain an array of recentuser and it will 
// be used to show the last 4 connected users in the login screen

type RecentUsersResponse = {
  recent_users: RecentUser[]
}
// this function checks the recentuser type and returns true if the value is a recentuser and false otherwise
// it will be used to validate the response from the server when fetching the recent users
// it will check if the value is an object, not null, has the email, name and last_connected_at
//  properties and that they are of the correct type

function isRecentUser(value: unknown): value is RecentUser {
  return (
    typeof value === 'object' &&
    value !== null &&
    'email' in value &&
    typeof value.email === 'string' &&
    'name' in value &&
    typeof value.name === 'string' &&
    'last_connected_at' in value &&
    typeof value.last_connected_at === 'string'
  )
}
// this function checks the recentusersresponse type and returns true if the value is a recentusersresponse and false otherwise
// it checks if the value is an object and not null,
// has the recent_users property and that it is an array of recentuser

function isRecentUsersResponse(value: unknown): value is RecentUsersResponse {
  return (
    typeof value === 'object' &&
    value !== null &&
    'recent_users' in value &&
    Array.isArray(value.recent_users) &&
    value.recent_users.every(isRecentUser)
  )
}
// Requests go through the API gateway; Vite proxies /api to it during development.

const apiGatewayUrl = import.meta.env.VITE_API_GATEWAY_URL ?? 'http://127.0.0.1:8000'
const loginEndpoint = `${apiGatewayUrl.replace(/\/+$/, '')}/api/v1/login`
// import.meta.env.VITE_API_GATEWAY_URL ?? ''
//this const determines the recent users endpoint
// it removes the last slash from login endpoint 
// and adds /recent-users to it

const recentUsersEndpoint = `${loginEndpoint.replace(/\/+$/, '')}/recent-users`

// this is the login function
// it takes an email and password as parameters
// it sends a post request to the login endpoint with the email and password in the body
// it returns a promise that resolves to a loginresponse if the request is successful

export async function login(email: string, password: string): Promise<LoginResponse> {
  const response = await fetch(loginEndpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })

// this const is the result of the response.json() method which parses the response body as json
// so basically it is equal to the json data returned from the server when the login request is made
  const result = await response.json()

// if the response is not ok, it throws an error

  if (!response.ok) {
    throw new Error(
      typeof result.detail === 'string' ? result.detail : 'Login failed',
    )
  }

  return result as LoginResponse
}

// this function fetches the recent users from the server
// it returns a promise that resolves to an array of recentuser if the request is successful

export async function getRecentUsers(): Promise<RecentUser[]> {

// response is the result of the fetch method which sends a get request to the recentUsersEndpoint

  const response = await fetch(recentUsersEndpoint)

// result is the result of the response.json() method which parses the response body as json
// so basically it is equal to the json data returned from the server when the request is made

  const result: unknown = await response.json()

// if the response is not ok, it throws an error
// it checks if the result is an object, not null, has the detail property and that it is a string

  if (!response.ok) {
    const detail =
      typeof result === 'object' &&
      result !== null &&
      'detail' in result &&
      typeof result.detail === 'string'
        ? result.detail
        : 'Could not load recent profiles'
    throw new Error(detail)
  }

// if the result is not a recentusersresponse, it throws an error with the following message

  if (!isRecentUsersResponse(result)) {
    throw new Error('The recent profiles response is invalid')
  }
// returns the recent_users property of the result which is an array of recentuser
  return result.recent_users
}