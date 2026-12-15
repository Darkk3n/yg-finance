// Local development only (backend setting DEV_LOGIN): sign in as any user by email, no passkey.
// The endpoint is left out of the OpenAPI schema on purpose, so it is called with plain fetch.
import { ApiError, NetworkError, type User } from './client'

export async function devSignIn(email: string): Promise<User> {
  let response: Response
  try {
    response = await fetch('/api/dev/sessions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email }),
    })
  } catch (cause) {
    throw new NetworkError(cause)
  }
  const body: unknown = await response.json().catch(() => undefined)
  if (!response.ok) throw new ApiError(response.status, body)
  return body as User
}
