// Every number and date the UI shows goes through this module (UI_DESIGN §6).
// Money arrives from the API as decimal strings ("1234.56") and is never turned into a float.

import { es } from '../i18n/es'

export const HOUSEHOLD_TIME_ZONE = 'America/Mexico_City'

const MINUS = '−' // "−", a real minus sign (§6), instead of the hyphen Intl produces.

const moneyFormat = new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN' })
const gridFormat = new Intl.NumberFormat('es-MX', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})
const integerFormat = new Intl.NumberFormat('es-MX', { maximumFractionDigits: 0 })

/** A decimal string from the API ("1234.56", "-80.00"). */
export type DecimalString = `${number}`

function withRealMinus(text: string): string {
  return text.replace('-', MINUS)
}

/** "$1,234.56", "−$1,234.56". Intl formats numeric strings exactly, with no float rounding. */
export function formatMoney(amount: DecimalString): string {
  return withRealMinus(moneyFormat.format(amount))
}

/** Pronóstico grid cells: no "$" (§6). "1,234.56", "−1,234.56". */
export function formatGridAmount(amount: DecimalString): string {
  return withRealMinus(gridFormat.format(amount))
}

export function formatInteger(value: number): string {
  return integerFormat.format(value)
}

/** "93%", without the space Intl's es-MX output adds. */
export function formatPercent(value: number): string {
  return `${Math.round(value)}%`
}

// ---- Dates ------------------------------------------------------------------
// Business dates are calendar dates ("YYYY-MM-DD"), never timestamps (docs/API.md §6).
// They are parsed by hand: new Date("2026-12-06") is UTC midnight, the previous day in Mexico.

export interface CalendarDate {
  year: number
  month: number // 1–12
  day: number
}

export function parseIsoDate(value: string): CalendarDate {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value)
  if (!match) throw new Error(`Not a YYYY-MM-DD date: ${value}`)
  return { year: Number(match[1]), month: Number(match[2]), day: Number(match[3]) }
}

export function toIsoDate(date: CalendarDate): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.year}-${pad(date.month)}-${pad(date.day)}`
}

/** Today's date in the household time zone, as "YYYY-MM-DD". */
export function todayIsoDate(now: Date = new Date()): string {
  // en-CA formats as YYYY-MM-DD.
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: HOUSEHOLD_TIME_ZONE,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(now)
}

function daysBetween(from: CalendarDate, to: CalendarDate): number {
  const ms = Date.UTC(to.year, to.month - 1, to.day) - Date.UTC(from.year, from.month - 1, from.day)
  return Math.round(ms / 86_400_000)
}

function monthShort(month: number): string {
  return es.dates.monthsShort[month - 1] ?? ''
}

function monthLong(month: number): string {
  return es.dates.monthsLong[month - 1] ?? ''
}

export function capitalize(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1)
}

/** "Hoy", "Ayer", "5 dic", or "5 dic 2025" for another year. */
export function formatDay(isoDate: string, todayIso: string = todayIsoDate()): string {
  const date = parseIsoDate(isoDate)
  const today = parseIsoDate(todayIso)
  const diff = daysBetween(date, today)
  if (diff === 0) return es.dates.today
  if (diff === 1) return es.dates.yesterday
  const base = `${date.day} ${monthShort(date.month)}`
  return date.year === today.year ? base : `${base} ${date.year}`
}

/** Day-group headers: "Hoy, 6 dic", "Ayer, 5 dic", "3 dic". */
export function formatDayHeader(isoDate: string, todayIso: string = todayIsoDate()): string {
  const relative = formatDay(isoDate, todayIso)
  const date = parseIsoDate(isoDate)
  const absolute = formatDay(isoDate, `${date.year + 1}-01-01`).replace(` ${date.year}`, '')
  const today = parseIsoDate(todayIso)
  const withYear = date.year === today.year ? absolute : `${absolute} ${date.year}`
  return relative === es.dates.today || relative === es.dates.yesterday
    ? `${relative}, ${withYear}`
    : withYear
}

/** Months arrive as "YYYY-MM". Short: "dic 2026". */
export function formatMonth(isoMonth: string): string {
  const [year, month] = isoMonth.split('-').map(Number)
  return `${monthShort(month ?? 0)} ${year}`
}

/** Long, for titles and month switchers: "Diciembre 2026". */
export function formatMonthTitle(isoMonth: string): string {
  const [year, month] = isoMonth.split('-').map(Number)
  return capitalize(`${monthLong(month ?? 0)} ${year}`)
}

// ---- Timestamps -------------------------------------------------------------
// Audit times (created_at, last_used_at, expires_at) are ISO timestamps; the UI shows them as
// the calendar day they fall on in the household time zone.

/** The household-time-zone day of a timestamp, as "YYYY-MM-DD". */
export function householdDate(timestamp: string): string {
  return todayIsoDate(new Date(timestamp))
}

/** "8 dic 2026": always with the year. */
export function formatFullDate(isoDate: string): string {
  const date = parseIsoDate(isoDate)
  return `${date.day} ${monthShort(date.month)} ${date.year}`
}

/** "15 dic", or "15 dic 2027" for another year. Never "Hoy" / "Ayer". */
export function formatShortDate(isoDate: string, todayIso: string = todayIsoDate()): string {
  const date = parseIsoDate(isoDate)
  const base = `${date.day} ${monthShort(date.month)}`
  return date.year === parseIsoDate(todayIso).year ? base : `${base} ${date.year}`
}

/** How long ago, in lowercase for the middle of a sentence: "hoy", "ayer", "hace 3 días", "5 dic". */
export function formatDaysAgo(isoDate: string, todayIso: string = todayIsoDate()): string {
  const diff = daysBetween(parseIsoDate(isoDate), parseIsoDate(todayIso))
  if (diff <= 0) return es.dates.today.toLowerCase()
  if (diff === 1) return es.dates.yesterday.toLowerCase()
  if (diff < 7) return es.dates.daysAgo(diff)
  return formatShortDate(isoDate, todayIso)
}
