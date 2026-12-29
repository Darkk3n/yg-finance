import { describe, expect, it } from 'vitest'

import { displayAmount, editableAmount, isPositiveAmount, parseAmount } from './money'

describe('parseAmount', () => {
  it.each([
    ['18500', '18500.00'],
    ['1234.5', '1234.50'],
    ['12,5', '12.50'],
    ['.5', '0.50'],
    ['5.', '5.00'],
    ['007', '7.00'],
    ['$1,234.50', '1234.50'],
    ['1,234', '1234.00'], // thousands, never 1.23
    ['1,234,567', '1234567.00'],
    ['9999999999.99', '9999999999.99'],
  ])('%s → %s', (text, amount) => expect(parseAmount(text)).toBe(amount))

  it.each(['', '.', 'abc', '1.234', '1,2345', '1.2.3', '1,23,4', '-5', '10000000000'])(
    'rejects "%s"',
    (text) => expect(parseAmount(text)).toBeNull(),
  )
})

it('only accepts amounts above zero', () => {
  expect(isPositiveAmount('0.01')).toBe(true)
  expect(isPositiveAmount('0.00')).toBe(false)
  expect(isPositiveAmount('')).toBe(false)
})

it('formats on blur and unformats on focus without changing the value', () => {
  expect(displayAmount('18500.00')).toBe('$18,500.00')
  expect(displayAmount('')).toBe('')
  expect(displayAmount('1.234')).toBe('1.234')
  expect(editableAmount('18500.00')).toBe('18500')
  expect(parseAmount(editableAmount('18500.00'))).toBe('18500.00')
  expect(editableAmount('18500.50')).toBe('18500.50')
})
