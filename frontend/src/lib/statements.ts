// Card statements and the quincena that pays them (DATA_MODEL §6.1), for the card form's
// "Así se pagan tus compras" preview and its late-payment warning (UI_DESIGN §4.10).
// Pure calendar math on CalendarDate values: no Date objects, no time zones.

import { parseIsoDate, type CalendarDate } from './format'

export type PayHalf = 1 | 2

export interface CardSchedule {
  payHalf: PayHalf
  statementCutDay: number // 1–31
  dueDay: number // 1–31
}

export interface Statement {
  /** First purchase day on this statement (the previous cut-off day). */
  from: CalendarDate
  /** Last purchase day on it (the day before its cut-off). */
  to: CalendarDate
  /** The cut-off date: it closes here, and a purchase on this day goes to the next one. */
  closesOn: CalendarDate
  /** The quincena payday that pays it: the first one with the card's half after `closesOn`. */
  paidOn: CalendarDate
  dueOn: CalendarDate
  /** `paidOn` falls after `dueOn`. */
  late: boolean
  /** Payday with the other half, when that one would be on time (for the warning's hint). */
  onTimeWithOtherHalf: CalendarDate | null
}

function lastDayOfMonth(year: number, month: number): number {
  // Day 0 of the next month is the last day of this one (month is 1-based here, 0-based in Date).
  return new Date(Date.UTC(year, month, 0)).getUTCDate()
}

function addMonths(year: number, month: number, count: number): { year: number; month: number } {
  const index = year * 12 + (month - 1) + count
  return { year: Math.floor(index / 12), month: (index % 12) + 1 }
}

/** Day `day` of a month, or its last day when the month is shorter (§6.1). */
function clampedDate(year: number, month: number, day: number): CalendarDate {
  return { year, month, day: Math.min(day, lastDayOfMonth(year, month)) }
}

function compare(a: CalendarDate, b: CalendarDate): number {
  return a.year - b.year || a.month - b.month || a.day - b.day
}

function previousDay(date: CalendarDate): CalendarDate {
  if (date.day > 1) return { ...date, day: date.day - 1 }
  const { year, month } = addMonths(date.year, date.month, -1)
  return { year, month, day: lastDayOfMonth(year, month) }
}

/** Payday of a quincena: the 15th, or the month's last day. */
export function payday(year: number, month: number, half: PayHalf): CalendarDate {
  return { year, month, day: half === 1 ? 15 : lastDayOfMonth(year, month) }
}

/** The first date with day `day` (clamped) strictly after `date`, this month or the next. */
function firstDayAfter(date: CalendarDate, day: number): CalendarDate {
  const sameMonth = clampedDate(date.year, date.month, day)
  if (compare(sameMonth, date) > 0) return sameMonth
  const next = addMonths(date.year, date.month, 1)
  return clampedDate(next.year, next.month, day)
}

/** The first payday with half `half` strictly after `date`. */
export function paydayAfter(date: CalendarDate, half: PayHalf): CalendarDate {
  const sameMonth = payday(date.year, date.month, half)
  if (compare(sameMonth, date) > 0) return sameMonth
  const next = addMonths(date.year, date.month, 1)
  return payday(next.year, next.month, half)
}

/** The cut-off date of the statement a purchase made on `day` lands on (§6.1 step 1). */
export function statementCloseFor(day: CalendarDate, cutDay: number): CalendarDate {
  const thisMonth = clampedDate(day.year, day.month, cutDay)
  if (compare(day, thisMonth) < 0) return thisMonth
  const next = addMonths(day.year, day.month, 1)
  return clampedDate(next.year, next.month, cutDay)
}

function statementClosingOn(closesOn: CalendarDate, card: CardSchedule): Statement {
  const before = addMonths(closesOn.year, closesOn.month, -1)
  const paidOn = paydayAfter(closesOn, card.payHalf)
  const dueOn = firstDayAfter(closesOn, card.dueDay)
  const otherPayday = paydayAfter(closesOn, card.payHalf === 1 ? 2 : 1)
  return {
    from: clampedDate(before.year, before.month, card.statementCutDay),
    to: previousDay(closesOn),
    closesOn,
    paidOn,
    dueOn,
    late: compare(paidOn, dueOn) > 0,
    onTimeWithOtherHalf: compare(otherPayday, dueOn) <= 0 ? otherPayday : null,
  }
}

/**
 * The statements a purchase made from `todayIso` on would land on: the open one and the
 * `count - 1` after it.
 */
export function upcomingStatements(
  card: CardSchedule,
  todayIso: string,
  count: number = 2,
): Statement[] {
  const statements: Statement[] = []
  let closesOn = statementCloseFor(parseIsoDate(todayIso), card.statementCutDay)
  for (let index = 0; index < count; index++) {
    statements.push(statementClosingOn(closesOn, card))
    const next = addMonths(closesOn.year, closesOn.month, 1)
    closesOn = clampedDate(next.year, next.month, card.statementCutDay)
  }
  return statements
}
