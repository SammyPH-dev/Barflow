// Sales tax of Quebec: GST 5 % + QST 9.975 % = 14.975 %
export const SALES_TAX_PERCENT = 14.975

// 14.975 % written as a whole number (14975 / 100000), so the calculation stays in whole cents, never floats
const TAX_NUMERATOR = 14975
const TAX_DENOMINATOR = 100000

// Tax on an amount in cents, rounded to the nearest cent. ex: 5600 (56.00 $) -> 839 (8.39 $)
export function salesTaxCents(cents: number): number {
    return Math.round((cents * TAX_NUMERATOR) / TAX_DENOMINATOR)
}
