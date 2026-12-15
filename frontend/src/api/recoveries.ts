import { api, unwrap } from './client'
import type { components } from './schema.gen'
import { deviceLabel } from '../lib/device'
import { createPasskeyCredential } from '../lib/passkeys'

export type Recovered = components['schemas']['RecoveryRead']

/**
 * Recover access with a recovery code: register challenge (checks the code without using it up)
 * → Face ID → new passkey + session cookie. The code is used up only when the passkey is saved.
 */
export async function recoverAccess(email: string, recoveryCode: string): Promise<Recovered> {
  const { options } = await unwrap(
    api.POST('/api/auth/challenges', {
      body: { purpose: 'register', email, recovery_code: recoveryCode },
    }),
  )
  const credential = await createPasskeyCredential(options)
  return unwrap(
    api.POST('/api/recoveries', {
      body: { email, recovery_code: recoveryCode, device_label: deviceLabel(), credential },
    }),
  )
}
