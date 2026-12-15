import { describe, expect, it } from 'vitest'

import { formatRecoveryCode, recoveryCodeLength } from './recoveryCode'

describe('formatRecoveryCode', () => {
  it('adds the dash after the 4th character', () => {
    expect(formatRecoveryCode('abcd')).toBe('abcd')
    expect(formatRecoveryCode('abcde')).toBe('abcd-e')
    expect(formatRecoveryCode('abcd2345')).toBe('abcd-2345')
  })

  it('lowercases and drops spaces, dashes and punctuation', () => {
    expect(formatRecoveryCode('ABCD 2345')).toBe('abcd-2345')
    expect(formatRecoveryCode(' ab-cd—23.45 ')).toBe('abcd-2345')
  })

  it('stops at 8 characters', () => {
    expect(formatRecoveryCode('abcd-2345-xyz')).toBe('abcd-2345')
  })

  it('keeps an already formatted code as it is', () => {
    expect(formatRecoveryCode('abcd-')).toBe('abcd')
    expect(formatRecoveryCode('abcd-2345')).toBe('abcd-2345')
  })
})

describe('recoveryCodeLength', () => {
  it('counts characters without the dash', () => {
    expect(recoveryCodeLength('abcd-23')).toBe(6)
    expect(recoveryCodeLength('')).toBe(0)
  })
})
