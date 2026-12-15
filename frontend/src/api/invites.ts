import { queryOptions } from '@tanstack/react-query'

import { api, unwrap, type User } from './client'
import { deviceLabel } from '../lib/device'
import { createPasskeyCredential } from '../lib/passkeys'

/** Invite details for the Aceptar invitación screen (household name, email). */
export function inviteQuery(token: string) {
  return queryOptions({
    queryKey: ['invite', token],
    queryFn: () => unwrap(api.GET('/api/invites/{token}', { params: { path: { token } } })),
    // Read once: each request counts toward the registration rate limit, and after
    // registering the invite is used, so a refetch would flip the screen to "no longer valid".
    staleTime: Infinity,
    refetchOnWindowFocus: false,
  })
}

/** Accept an invite: register challenge → Face ID → user + first passkey + session cookie. */
export async function registerWithInvite(token: string, displayName: string): Promise<User> {
  const { options } = await unwrap(
    api.POST('/api/auth/challenges', { body: { purpose: 'register', invite_token: token } }),
  )
  const credential = await createPasskeyCredential(options)
  return unwrap(
    api.POST('/api/users', {
      body: {
        invite_token: token,
        display_name: displayName,
        device_label: deviceLabel(),
        credential,
      },
    }),
  )
}

export const INVITE_ERROR_CODES = ['invite_invalid', 'invite_expired', 'invite_used']
