import { describe, expect, it } from 'vitest'

import {
  formatDay,
  formatDayHeader,
  formatGridAmount,
  formatMoney,
  formatMonth,
  formatMonthTitle,
  formatPercent,
  todayIsoDate,
} from './format'

describe('money', () => {
  it('formats MXN with two decimals and thousands separators', () => {
    expect(formatMoney('1234.56')).toBe('$1,234.56')
    expect(formatMoney('0.5')).toBe('$0.50')
    expect(formatMoney('12000')).toBe('$12,000.00')
  })

  it('uses a real minus sign for negatives', () => {
    expect(formatMoney('-1234.56')).toBe('−$1,234.56')
  })

  it('does not round through floating point', () => {
    expect(formatMoney('9007199254740993.10')).toBe('$9,007,199,254,740,993.10')
  })

  it('omits the currency symbol in grid cells', () => {
    expect(formatGridAmount('1234.5')).toBe('1,234.50')
    expect(formatGridAmount('-80')).toBe('−80.00')
  })

  it('formats percentages without a space', () => {
    expect(formatPercent(92.6)).toBe('93%')
  })
})

describe('dates', () => {
  const today = '2026-12-06'

  it('uses relative words for today and yesterday', () => {
    expect(formatDay('2026-12-06', today)).toBe('Hoy')
    expect(formatDay('2026-12-05', today)).toBe('Ayer')
  })

  it('shows day and short month, adding the year only for another year', () => {
    expect(formatDay('2026-12-03', today)).toBe('3 dic')
    expect(formatDay('2025-12-05', today)).toBe('5 dic 2025')
    expect(formatDay('2026-09-14', today)).toBe('14 sep')
  })

  it('handles yesterday across a year boundary', () => {
    expect(formatDay('2026-12-31', '2027-01-01')).toBe('Ayer')
  })

  it('builds day-group headers', () => {
    expect(formatDayHeader('2026-12-06', today)).toBe('Hoy, 6 dic')
    expect(formatDayHeader('2026-12-05', today)).toBe('Ayer, 5 dic')
    expect(formatDayHeader('2026-12-03', today)).toBe('3 dic')
  })

  it('formats months', () => {
    expect(formatMonth('2026-12')).toBe('dic 2026')
    expect(formatMonthTitle('2026-12')).toBe('Diciembre 2026')
  })

  it('computes today in Mexico City, not UTC', () => {
    // 05:30 UTC on 7 Dec is still 23:30 on 6 Dec in Mexico City (UTC−6).
    expect(todayIsoDate(new Date('2026-12-07T05:30:00Z'))).toBe('2026-12-06')
  })
})
