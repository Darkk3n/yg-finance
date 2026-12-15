import { ApiError, NetworkError } from '../api/client'
import { es } from '../i18n/es'

/** The toast text for a failure that doesn't belong to a field (UI_DESIGN §5). */
export function errorMessage(error: unknown): string {
  if (error instanceof NetworkError) return es.errors.offline
  if (error instanceof ApiError && error.code === 'rate_limited') return es.errors.rateLimited
  return es.errors.generic
}
