import { describe, expect, it } from 'vitest'

import { safeNextPath } from './redirect'

describe('safeNextPath', () => {
  it('keeps paths inside the app, with their search', () => {
    expect(safeNextPath('/expenses?group=cash')).toBe('/expenses?group=cash')
    expect(safeNextPath('/')).toBe('/')
  })

  it.each([
    'https://evil.example.com',
    '//evil.example.com',
    '/\\evil.example.com',
    'expenses',
    '',
    42,
    undefined,
  ])('rejects %j', (value) => {
    expect(safeNextPath(value)).toBeUndefined()
  })
})
