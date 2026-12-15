// Mi cuenta (UI_DESIGN §4.13): the signed-in user's profile, passkeys, recovery codes and
// household. The profile itself is `sessionQuery` (GET /api/me).
import { queryOptions } from '@tanstack/react-query'

import { api, unwrap, type User } from './client'
import type { components } from './schema.gen'
import { deviceLabel } from '../lib/device'
import { createPasskeyCredential, getPasskeyCredential } from '../lib/passkeys'

export type Passkey = components['schemas']['PasskeyRead']
export type Household = components['schemas']['HouseholdRead']

export const passkeysQuery = queryOptions({
  queryKey: ['me', 'passkeys'],
  queryFn: async () => (await unwrap(api.GET('/api/me/passkeys'))).items,
})

export const householdQuery = queryOptions({
  queryKey: ['household'],
  queryFn: () => unwrap(api.GET('/api/household')),
})

export function updateDisplayName(displayName: string): Promise<User> {
  return unwrap(api.PATCH('/api/me', { body: { display_name: displayName } }))
}

/** One more passkey for the signed-in user, on this device: challenge → Face ID → saved. */
export async function addPasskey(): Promise<Passkey> {
  const { options } = await unwrap(
    api.POST('/api/auth/challenges', { body: { purpose: 'register' } }),
  )
  const credential = await createPasskeyCredential(options)
  return unwrap(api.POST('/api/me/passkeys', { body: { credential, device_label: deviceLabel() } }))
}

export function renamePasskey(id: string, deviceLabelText: string): Promise<Passkey> {
  return unwrap(
    api.PATCH('/api/me/passkeys/{passkey_id}', {
      params: { path: { passkey_id: id } },
      body: { device_label: deviceLabelText },
    }),
  )
}

/** Deleting the last one answers 409 `last_passkey`. */
export async function deletePasskey(id: string): Promise<void> {
  await unwrap(
    api.DELETE('/api/me/passkeys/{passkey_id}', { params: { path: { passkey_id: id } } }),
  )
}

/** A fresh Face ID / passkey check inside the session; lasts 5 minutes on the server. */
export async function reauthenticate(): Promise<void> {
  const { options } = await unwrap(
    api.POST('/api/auth/challenges', { body: { purpose: 'reauth' } }),
  )
  const credential = await getPasskeyCredential(options)
  await unwrap(api.POST('/api/auth/reauth', { body: { credential } }))
}
