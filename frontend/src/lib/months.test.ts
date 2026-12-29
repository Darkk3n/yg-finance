import { expect, it } from 'vitest'

import { addMonths, currentMonth, paydayOf } from './months'

it('adds months across years', () => {
  expect(addMonths('2026-12', 1)).toBe('2027-01')
  expect(addMonths('2027-01', -1)).toBe('2026-12')
  expect(addMonths('2026-05', 24)).toBe('2028-05')
})

it('takes the month from a date', () => expect(currentMonth('2026-12-31')).toBe('2026-12'))

it('finds the payday of a quincena', () => {
  expect(paydayOf('2026-12', 1)).toBe('2026-12-15')
  expect(paydayOf('2027-02', 2)).toBe('2027-02-28')
})
