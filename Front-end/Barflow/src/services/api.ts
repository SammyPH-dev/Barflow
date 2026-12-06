// Every request of the pages goes to the API Gateway, never to a service directly.
// The gateway checks the token, then forwards the request to the right service.
const gatewayUrl = import.meta.env.VITE_API_GATEWAY_URL ?? "http://127.0.0.1:8000"

// Error sent back by the gateway or a service. status = HTTP code (0 = the gateway could not be reached)
export class ApiError extends Error {
    status: number

    constructor(status: number, message: string) {
        super(message)
        this.status = status
    }
}

// Sends a request to the gateway with the token of the logged in user, and returns the JSON answer.
// path: the route after the gateway address, ex: "/api/v1/inventory/stock"
export async function apiRequest<T>(
    path: string,
    accessToken: string,
    options: RequestInit = {},
    timeoutMs?: number,
): Promise<T> {
    let response: Response
    const timeoutController = timeoutMs ? new AbortController() : null;
    const timeoutId = timeoutController
        ? window.setTimeout(() => timeoutController.abort(), timeoutMs)
        : null;
    try {
        response = await fetch(`${gatewayUrl}${path}`, {
            ...options,
            signal: options.signal ?? timeoutController?.signal,
            headers: {
                "Content-Type": "application/json",
                Authorization: `Bearer ${accessToken}`,
                ...options.headers,
            },
        })
    } catch {
        if (timeoutController?.signal.aborted) {
            throw new ApiError(0, "The request timed out. Please try again.")
        }
        // the network is down or the gateway is not started
        throw new ApiError(0, "The server cannot be reached. Check the connection.")
    } finally {
        if (timeoutId !== null) {
            window.clearTimeout(timeoutId);
        }
    }

    // every service answers errors as {"detail": "message"}
    const body = await response.json().catch(() => null)
    if (!response.ok) {
        const detail = typeof body?.detail === "string" ? body.detail : `Request failed (${response.status}).`
        throw new ApiError(response.status, detail)
    }

    return body as T
}
