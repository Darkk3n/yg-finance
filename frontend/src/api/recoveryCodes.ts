import { queryOptions } from '@tanstack/react-query'

import { api, unwrap } from './client'

/** How many unused codes are left (the codes themselves are never shown again). */
export const recoveryCodesCountQuery = queryOptions({
  queryKey: ['me', 'recovery-codes'],
  queryFn: async () => (await unwrap(api.GET('/api/me/recovery-codes'))).remaining,
})

/**
 * A new set of 10 codes, replacing the old ones. Needs a passkey check in the last 5 minutes
 * (signing in counts), else 403 `reauth_required`. The response is the only time they're shown.
 */
export async function generateRecoveryCodes(): Promise<string[]> {
  const { codes } = await unwrap(api.POST('/api/me/recovery-codes'))
  return codes
}
