import type { MesureUnit } from "../types"

// "10000.000" + "ml" -> "10 L", "500.000" + "g" -> "500 g"
export function formatQuantity(value: string, unit: MesureUnit): string {
    const n = Number(value)
    if (unit === "ml") return n >= 1000 ? `${n / 1000} L` : `${n} ml`
    if (unit === "g") return `${n} g`
    return `${n} ${n === 1 ? "unit" : "units"}`
}

// 1400 -> "14.00 $" built from whole numbers only to avoid float rounding errors
export function formatMoney(cents: number): string {
    const sign = cents < 0 ? "-" : ""
    const absolute = Math.abs(cents)
    const dollars = Math.floor(absolute / 100)
    const rest = String(absolute % 100).padStart(2, "0")
    return `${sign}${dollars}.${rest} $`
}

// Money sent by the inventory service as text with more than 2 decimals (ex: unit_price "0.018667")
// "0.018667" -> 2 cents (rounded half up). Read digit by digit from the text to avoid float rounding errors
export function decimalToCents(value: string): number {
    const negative = value.trim().startsWith("-")
    const [whole, fraction = ""] = value.trim().replace("-", "").split(".")
    const digits = fraction.padEnd(3, "0")
    let cents = Number(whole || "0") * 100 + Number(digits.slice(0, 2))
    if (Number(digits[2]) >= 5) cents += 1 // third decimal decides the rounding
    return negative ? -cents : cents
}

// "0.018667" -> "0.02 $": the front end always shows 2 decimals, even if the service sends more
export function formatDecimalMoney(value: string): string {
    return formatMoney(decimalToCents(value))
}

// "2026-12-30" -> "Dec 30, 2026"
export function formatDate(value: string): string {
    const [year, month, day] = value.split("-").map(Number)
    return new Date(year, month - 1, day).toLocaleDateString("en-CA", { year: "numeric", month: "short", day: "numeric" })
}
