import { describe, expect, it } from 'vitest'

import { deviceLabel, shouldOfferInstall } from './device'

const IPHONE_SAFARI =
  'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'
const IPHONE_CHROME =
  'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/138.0 Mobile/15E148 Safari/604.1'
// iPadOS Safari asks for desktop sites: same user agent as a Mac.
const MAC_SAFARI =
  'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Safari/605.1.15'
const WINDOWS_CHROME =
  'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0 Safari/537.36'
const ANDROID_CHROME =
  'Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0 Mobile Safari/537.36'

const phone = (userAgent: string) => ({ userAgent, maxTouchPoints: 5 })
const desktop = (userAgent: string) => ({ userAgent, maxTouchPoints: 0 })

describe('deviceLabel', () => {
  it.each([
    [phone(IPHONE_SAFARI), 'iPhone'],
    [phone(MAC_SAFARI), 'iPad'],
    [desktop(MAC_SAFARI), 'Mac'],
    [desktop(WINDOWS_CHROME), 'Windows'],
    [phone(ANDROID_CHROME), 'Android'],
    [desktop('curl/8.0'), undefined],
  ])('%o → %s', (device, label) => {
    expect(deviceLabel(device)).toBe(label)
  })
})

describe('shouldOfferInstall', () => {
  it('offers it in iPhone and iPad Safari', () => {
    expect(shouldOfferInstall(phone(IPHONE_SAFARI), false)).toBe(true)
    expect(shouldOfferInstall(phone(MAC_SAFARI), false)).toBe(true)
  })

  it('not once installed, in other browsers or on computers', () => {
    expect(shouldOfferInstall(phone(IPHONE_SAFARI), true)).toBe(false)
    expect(shouldOfferInstall(phone(IPHONE_CHROME), false)).toBe(false)
    expect(shouldOfferInstall(desktop(MAC_SAFARI), false)).toBe(false)
    expect(shouldOfferInstall(phone(ANDROID_CHROME), false)).toBe(false)
  })
})
