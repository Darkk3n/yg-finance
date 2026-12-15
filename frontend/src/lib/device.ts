// Device detection for the passkey label ("iPhone", "Mac") and the iOS install screen
// (UI_DESIGN §4.14). The server can't tell an iPad from a Mac; the browser can.

interface DeviceInfo {
  userAgent: string
  maxTouchPoints: number
}

function currentDevice(): DeviceInfo {
  return { userAgent: navigator.userAgent, maxTouchPoints: navigator.maxTouchPoints }
}

/** iPadOS Safari reports a Mac user agent; a touch screen gives it away. */
function isIpad({ userAgent, maxTouchPoints }: DeviceInfo): boolean {
  return /iPad/.test(userAgent) || (/Macintosh/.test(userAgent) && maxTouchPoints > 1)
}

/** Default label of a new passkey, or undefined when unknown (the API makes it optional). */
export function deviceLabel(device: DeviceInfo = currentDevice()): string | undefined {
  const { userAgent } = device
  if (/iPhone|iPod/.test(userAgent)) return 'iPhone'
  if (isIpad(device)) return 'iPad'
  if (/Android/.test(userAgent)) return 'Android'
  if (/Macintosh/.test(userAgent)) return 'Mac'
  if (/Windows/.test(userAgent)) return 'Windows'
  if (/CrOS/.test(userAgent)) return 'Chromebook'
  if (/Linux/.test(userAgent)) return 'Linux'
  return undefined
}

/**
 * Safari on iPhone/iPad, not yet installed: the only place the "Agrégala a tu pantalla de
 * inicio" screen is shown (iOS has no install prompt). Other iOS browsers add "CriOS", "FxiOS"…
 */
export function shouldOfferInstall(
  device: DeviceInfo = currentDevice(),
  standalone: boolean = isStandalone(),
): boolean {
  const { userAgent } = device
  const ios = /iPhone|iPod/.test(userAgent) || isIpad(device)
  const safari = /Safari/.test(userAgent) && !/CriOS|FxiOS|EdgiOS|OPiOS|GSA\//.test(userAgent)
  return ios && safari && !standalone
}

/** Running as the installed Home Screen app. */
function isStandalone(): boolean {
  const iosStandalone = (navigator as Navigator & { standalone?: boolean }).standalone === true
  return iosStandalone || window.matchMedia('(display-mode: standalone)').matches
}
