import type { CartItem } from './types.ts'

export async function submitCart(token:string, items: CartItem[]) {
    const response = await fetch('/api/v1/orders/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
            table_number: 'T-1',
            items: items.map((item) => ({
                recipes_id: Number(item.id),
                quantity: item.quantity ?? 1,
                special_instruction: item.modifiers ?? null,
            })),
        }),
    });

    const result = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof result.detail === 'string'
                ? result.detail
                : `Order request failed (${response.status})`
        );
    }

    return result;
}