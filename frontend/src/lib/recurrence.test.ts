import { describe, expect, it } from 'vitest'

import {
  amountChangeRange,
  monthRange,
  recurrenceDetail,
  type RecurrenceFields,
} from './recurrence'

const item = (fields: Partial<RecurrenceFields>): RecurrenceFields => ({
  recurrence: 'every_pay_period',
  pay_half: null,
  start_month: '2026-01',
  end_month: null,
  ...fields,
})

describe('amountChangeRange', () => {
  const now = '2026-12'

  it('defaults to next month', () => {
    expect(amountChangeRange(item({}), now)).toEqual({
      min: '2026-02',
      max: null,
      initial: '2027-01',
    })
  })

  it('starts after the first month of an item that begins later', () => {
    expect(amountChangeRange(item({ start_month: '2027-03' }), now)?.initial).toBe('2027-04')
  })

  it('stays within the last month of an item that ends', () => {
    expect(amountChangeRange(item({ end_month: '2026-12' }), now)?.initial).toBe('2026-12')
  })

  it('is empty for a single month', () => {
    expect(amountChangeRange(item({ end_month: '2026-01' }), now)).toBeNull()
    expect(
      amountChangeRange(item({ recurrence: 'one_time', end_month: '2026-01' }), now),
    ).toBeNull()
  })
})

it('describes an item in a list row', () => {
  expect(recurrenceDetail(item({}))).toBe('Cada quincena · desde ene 2026')
  expect(recurrenceDetail(item({ recurrence: 'monthly', pay_half: 2, end_month: '2026-06' }))).toBe(
    'Mensual · desde ene 2026 · hasta jun 2026',
  )
  expect(
    recurrenceDetail(
      item({ recurrence: 'one_time', pay_half: 2, start_month: '2027-02', end_month: '2027-02' }),
    ),
  ).toBe('Una sola vez · 28 feb 2027')
})

it('shows the months of an earlier amount', () => {
  expect(monthRange('2026-01', '2026-11')).toBe('ene 2026 – nov 2026')
  expect(monthRange('2026-01', '2026-01')).toBe('ene 2026')
})
