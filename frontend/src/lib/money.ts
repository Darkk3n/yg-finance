// The amount field's text ⇄ the API's decimal strings (UI_DESIGN §6, "Input"). No floats.

import { formatMoney, type DecimalString } from './format'

const MAX_INTEGER_DIGITS = 10 // NUMERIC(12,2)

/**
 * What the user typed or pasted → the canonical decimal string ("1234.50"), or null when it isn't
 * an amount with at most two decimals. A comma works as the decimal separator ("12,5") unless it
 * can only be grouping thousands ("1,234", "1,234.50").
 */
export function parseAmount(text: string): DecimalString | null {
  let clean = text.replace(/[$\s]/g, '')
  if (/^\d{1,3}(,\d{3})+(\.\d*)?$/.test(clean)) clean = clean.replaceAll(',', '')
  else clean = clean.replace(',', '.')

  const match = /^(\d*)(?:\.(\d{0,2}))?$/.exec(clean)
  if (!match) return null
  const decimals = match[2] ?? ''
  if (!match[1] && !decimals) return null // "", "."
  const integer = (match[1] ?? '').replace(/^0+(?=\d)/, '') || '0'
  if (integer.length > MAX_INTEGER_DIGITS) return null
  return `${integer}.${decimals.padEnd(2, '0')}` as DecimalString
}

export function isPositiveAmount(text: string): boolean {
  const amount = parseAmount(text)
  return amount !== null && /[1-9]/.test(amount)
}

/** Out of focus: "$1,234.50". Text that isn't an amount stays as typed, to be corrected. */
export function displayAmount(value: string): string {
  const amount = parseAmount(value)
  return amount === null ? value : formatMoney(amount)
}

/** While editing: "1234.5" → "1234.50", "18500.00" → "18500". */
export function editableAmount(value: string): string {
  return (parseAmount(value) ?? value).replace(/\.00$/, '')
}
