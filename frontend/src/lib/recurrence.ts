// What the Ingresos and Gastos fijos screens share: how a repeating item reads in a list, what its
// form sends, and when an amount change can start (DATA_MODEL §5, UI_DESIGN §4.7).

import type { components } from '../api/schema.gen'
import { es } from '../i18n/es'
import { formatFullDate, formatMonth } from './format'
import { addMonths, currentMonth, paydayOf } from './months'
import type { PayHalf } from './statements'

export type RecurrenceKind = components['schemas']['RecurrenceKind']

export interface RecurrenceFields {
  recurrence: RecurrenceKind
  pay_half: PayHalf | null
  start_month: string
  end_month: string | null
}

/**
 * The form's values as the API stores them: every-quincena items have no half, and a one-time
 * item ends the month it starts. Comparing this with the saved row is what makes "Una vez" →
 * "Mensual" send `end_month: null`; without it the item would keep ending in its only month.
 */
export function recurrenceFields(values: {
  recurrence: RecurrenceKind
  payHalf?: PayHalf | undefined
  startMonth: string
  endMonth: string | null
}): RecurrenceFields {
  const { recurrence, payHalf, startMonth, endMonth } = values
  return {
    recurrence,
    pay_half: recurrence === 'every_pay_period' ? null : (payHalf ?? null),
    start_month: startMonth,
    end_month: recurrence === 'one_time' ? startMonth : endMonth,
  }
}

/** The fields of `next` that differ from the saved row: the body of a PATCH (API.md §3). */
export function changedFields<T extends object>(saved: T, next: T): Partial<T> {
  const changes: Partial<T> = {}
  for (const key of Object.keys(next) as (keyof T)[]) {
    if (next[key] !== saved[key]) changes[key] = next[key]
  }
  return changes
}

export interface AmountChangeRange {
  min: string
  /** null: the item has no end. */
  max: string | null
  /** Next month, or the closest month allowed. */
  initial: string
}

/**
 * The months a new amount can start in: after the item's first month, up to its last. null when
 * there are none (a single month), so a new amount can only be a correction.
 */
export function amountChangeRange(
  { recurrence, start_month, end_month }: RecurrenceFields,
  thisMonth: string = currentMonth(),
): AmountChangeRange | null {
  const min = addMonths(start_month, 1)
  if (recurrence === 'one_time' || (end_month !== null && end_month < min)) return null
  let initial = addMonths(thisMonth, 1)
  if (initial < min) initial = min
  if (end_month !== null && initial > end_month) initial = end_month
  return { min, max: end_month, initial }
}

/** "Cada quincena · desde dic 2026 · hasta jun 2027", "Una sola vez · 15 dic 2026". */
export function recurrenceDetail(item: RecurrenceFields): string {
  const label = es.enums.recurrenceDetail[item.recurrence]
  if (item.recurrence === 'one_time') {
    const day = formatFullDate(paydayOf(item.start_month, item.pay_half ?? 1))
    return `${label} · ${day}`
  }
  const since = `${label} · ${es.recurrence.since(formatMonth(item.start_month))}`
  return item.end_month === null
    ? since
    : `${since} · ${es.recurrence.until(formatMonth(item.end_month))}`
}

/** Historial: "ene 2026 – nov 2026", or one month. */
export function monthRange(start: string, end: string | null): string {
  if (end === null) return es.recurrence.since(formatMonth(start))
  return start === end ? formatMonth(start) : `${formatMonth(start)} – ${formatMonth(end)}`
}
