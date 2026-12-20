import { describe, expect, it } from 'vitest'

import { parseIsoDate, type CalendarDate } from './format'
import { paydayAfter, statementCloseFor, upcomingStatements, type CardSchedule } from './statements'

function iso(date: CalendarDate | null): string | null {
  if (!date) return null
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.year}-${pad(date.month)}-${pad(date.day)}`
}

const bbvaG: CardSchedule = { payHalf: 1, statementCutDay: 5, dueDay: 24 }

describe('statementCloseFor (DATA_MODEL §6.1 step 1)', () => {
  it('a purchase before the cut-off closes this month', () => {
    expect(iso(statementCloseFor(parseIsoDate('2026-12-03'), 5))).toBe('2026-12-05')
  })

  it('a purchase on or after the cut-off day goes to the next statement', () => {
    expect(iso(statementCloseFor(parseIsoDate('2026-12-05'), 5))).toBe('2027-01-05')
    expect(iso(statementCloseFor(parseIsoDate('2026-12-06'), 5))).toBe('2027-01-05')
  })

  it('a cut-off day past the end of a short month means its last day', () => {
    expect(iso(statementCloseFor(parseIsoDate('2027-02-10'), 31))).toBe('2027-02-28')
    expect(iso(statementCloseFor(parseIsoDate('2028-02-29'), 30))).toBe('2028-03-30')
    expect(iso(statementCloseFor(parseIsoDate('2027-01-31'), 31))).toBe('2027-02-28')
  })
})

describe('paydayAfter', () => {
  it('is strictly after the date', () => {
    expect(iso(paydayAfter(parseIsoDate('2026-12-15'), 1))).toBe('2027-01-15')
    expect(iso(paydayAfter(parseIsoDate('2026-12-14'), 1))).toBe('2026-12-15')
    expect(iso(paydayAfter(parseIsoDate('2027-02-20'), 2))).toBe('2027-02-28')
    expect(iso(paydayAfter(parseIsoDate('2026-12-31'), 2))).toBe('2027-01-31')
  })
})

describe('upcomingStatements', () => {
  it('follows the DATA_MODEL example: BBVA G, cut-off 5, paid the 15th, due the 24th', () => {
    // Bought 3 dic → closes 5 dic → paid 15 dic; bought 6 dic → closes 5 ene → paid 15 ene.
    const [open, next] = upcomingStatements(bbvaG, '2026-12-03')
    expect(iso(open!.from)).toBe('2026-11-05')
    expect(iso(open!.to)).toBe('2026-12-04')
    expect(iso(open!.closesOn)).toBe('2026-12-05')
    expect(iso(open!.paidOn)).toBe('2026-12-15')
    expect(iso(open!.dueOn)).toBe('2026-12-24')
    expect(open!.late).toBe(false)
    expect(iso(next!.from)).toBe('2026-12-05')
    expect(iso(next!.paidOn)).toBe('2027-01-15')
  })

  it('on the cut-off day the open statement is already the next one', () => {
    const [open] = upcomingStatements(bbvaG, '2026-12-05')
    expect(iso(open!.closesOn)).toBe('2027-01-05')
    expect(iso(open!.paidOn)).toBe('2027-01-15')
  })

  it('warns when the payday falls after the due date, with the other half as a hint', () => {
    // UI_DESIGN §4.10 example: cut-off 20, due the 5th, paid the 15th.
    const card: CardSchedule = { payHalf: 1, statementCutDay: 20, dueDay: 5 }
    const [open] = upcomingStatements(card, '2026-12-01')
    expect(iso(open!.closesOn)).toBe('2026-12-20')
    expect(iso(open!.dueOn)).toBe('2027-01-05')
    expect(iso(open!.paidOn)).toBe('2027-01-15')
    expect(open!.late).toBe(true)
    expect(iso(open!.onTimeWithOtherHalf)).toBe('2026-12-31')
  })

  it('gives no hint when the other half would be late too', () => {
    // Closes 28 dic and is due 30 dic: paid 31 dic is late, and 15 ene would be later still.
    const card: CardSchedule = { payHalf: 2, statementCutDay: 28, dueDay: 30 }
    const [open] = upcomingStatements(card, '2026-12-01')
    expect(iso(open!.closesOn)).toBe('2026-12-28')
    expect(iso(open!.dueOn)).toBe('2026-12-30')
    expect(iso(open!.paidOn)).toBe('2026-12-31')
    expect(open!.late).toBe(true)
    expect(open!.onTimeWithOtherHalf).toBeNull()
  })

  it('a payday on the due date is on time', () => {
    const card: CardSchedule = { payHalf: 1, statementCutDay: 5, dueDay: 15 }
    const [open] = upcomingStatements(card, '2026-12-01')
    expect(iso(open!.paidOn)).toBe('2026-12-15')
    expect(iso(open!.dueOn)).toBe('2026-12-15')
    expect(open!.late).toBe(false)
  })

  it('clamps cut-off and due days in short months', () => {
    const card: CardSchedule = { payHalf: 2, statementCutDay: 31, dueDay: 31 }
    const [open, next] = upcomingStatements(card, '2027-02-10')
    expect(iso(open!.from)).toBe('2027-01-31')
    expect(iso(open!.to)).toBe('2027-02-27')
    expect(iso(open!.closesOn)).toBe('2027-02-28')
    expect(iso(open!.dueOn)).toBe('2027-03-31')
    expect(iso(open!.paidOn)).toBe('2027-03-31')
    expect(iso(next!.from)).toBe('2027-02-28')
    expect(iso(next!.closesOn)).toBe('2027-03-31')
  })
})
