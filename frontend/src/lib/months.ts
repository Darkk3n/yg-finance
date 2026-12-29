// Month math on the API's "YYYY-MM" strings. They sort as text, so `<` and `>` compare them.

import { toIsoDate, todayIsoDate } from './format'
import { payday, type PayHalf } from './statements'

export function toIsoMonth(year: number, month: number): string {
  return `${String(year).padStart(4, '0')}-${String(month).padStart(2, '0')}`
}

export function monthYear(isoMonth: string): number {
  return Number(isoMonth.slice(0, 4))
}

/** This month in the household time zone. */
export function currentMonth(todayIso: string = todayIsoDate()): string {
  return todayIso.slice(0, 7)
}

export function addMonths(isoMonth: string, count: number): string {
  const index = monthYear(isoMonth) * 12 + Number(isoMonth.slice(5, 7)) - 1 + count
  return toIsoMonth(Math.floor(index / 12), (index % 12) + 1)
}

/** The payday of a quincena as "YYYY-MM-DD": the 15th, or the month's last day. */
export function paydayOf(isoMonth: string, half: PayHalf): string {
  return toIsoDate(payday(monthYear(isoMonth), Number(isoMonth.slice(5, 7)), half))
}
