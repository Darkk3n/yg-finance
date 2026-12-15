// The typed API client (UI_DESIGN §10). Types come from the backend's OpenAPI schema:
// after changing an endpoint, run `pnpm api:types` at the repo root to regenerate schema.gen.ts.
import createClient from 'openapi-fetch'

import type { components, paths } from './schema.gen'

export type ErrorBody = components['schemas']['ErrorResponse']
export type User = components['schemas']['UserRead']

/** An error response from our API, with its stable English `code` (API.md §7). */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly body: ErrorBody | undefined

  constructor(status: number, body: unknown) {
    const parsed = isErrorBody(body) ? body : undefined
    const code = parsed?.code ?? 'internal_error' // e.g. a proxy's HTML 502 page
    super(`${status} ${code}`)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.body = parsed
  }
}

/** The request got no response at all (offline, DNS, connection refused). */
export class NetworkError extends Error {
  constructor(cause: unknown) {
    super('Network request failed', { cause })
    this.name = 'NetworkError'
  }
}

function isErrorBody(value: unknown): value is ErrorBody {
  return (
    typeof value === 'object' && value !== null && typeof (value as ErrorBody).code === 'string'
  )
}

// Same origin: the frontend and /api are served from one domain (Vite proxies /api in dev), so
// the session cookie travels with every request and no CORS is involved.
export const api = createClient<paths>({ baseUrl: '' })

/**
 * Await an `api.GET/POST/...` call and return its data, or throw `ApiError` / `NetworkError`.
 * Lets TanStack Query and mutation handlers use plain try/catch instead of `{ data, error }`.
 */
export async function unwrap<T>(
  request: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  let result: Awaited<typeof request>
  try {
    result = await request
  } catch (cause) {
    throw new NetworkError(cause)
  }
  if (!result.response.ok) {
    throw new ApiError(result.response.status, result.error)
  }
  return result.data as T
}

export function isUnauthorized(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401
}
