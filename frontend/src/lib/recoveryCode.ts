// Recovery codes are 8 characters shown as "xxxx-xxxx" (backend/app/security/codes.py).

export const RECOVERY_CODE_LENGTH = 8

/** "<n> de 10 disponibles" turns `warning` at this many or fewer (UI_DESIGN §4.13). */
export const FEW_RECOVERY_CODES_LEFT = 3

/**
 * Format what the user typed or pasted as "xxxx-xxxx": lowercase, letters and digits only (spaces,
 * dashes and other punctuation dropped), at most 8 characters, a dash after the 4th.
 * Look-alikes the codes never use (0 o 1 l i) are kept: the server answers "incorrect".
 */
export function formatRecoveryCode(input: string): string {
  const chars = input
    .toLowerCase()
    .replace(/[^a-z0-9]/g, '')
    .slice(0, RECOVERY_CODE_LENGTH)
  return chars.length > 4 ? `${chars.slice(0, 4)}-${chars.slice(4)}` : chars
}

/** How many code characters were typed, without the dash. */
export function recoveryCodeLength(code: string): number {
  return code.replace(/-/g, '').length
}
