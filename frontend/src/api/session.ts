import { queryOptions } from '@tanstack/react-query'

import { api, isUnauthorized, unwrap, type User } from './client'
import { getPasskeyCredential } from '../lib/passkeys'

/** Who is signed in. A 401 means nobody: the app layout redirects to /login. */
export const sessionQuery = queryOptions({
  queryKey: ['session'],
  queryFn: () => unwrap(api.GET('/api/me')),
})

/** Passkey login: challenge → Face ID → session cookie. Returns the signed-in user. */
export async function logIn(): Promise<User> {
  const { options } = await unwrap(api.POST('/api/auth/challenges', { body: { purpose: 'login' } }))
  const credential = await getPasskeyCredential(options)
  return unwrap(api.POST('/api/sessions', { body: { credential } }))
}

/** Sign out this device. An already-ended session counts as signed out. */
export async function logOut(): Promise<void> {
  try {
    await unwrap(api.DELETE('/api/sessions/current'))
  } catch (error) {
    if (!isUnauthorized(error)) throw error
  }
}
