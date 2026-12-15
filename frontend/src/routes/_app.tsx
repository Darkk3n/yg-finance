import { createFileRoute, redirect, useRouter } from '@tanstack/react-router'

import { isUnauthorized } from '../api/client'
import { sessionQuery } from '../api/session'
import { AppShell } from '../components/AppShell'
import { es } from '../i18n/es'

const SessionCheckError = () => {
  const router = useRouter()
  return (
    <main className="flex min-h-dvh flex-col items-center justify-center gap-2 p-6 text-center">
      <p className="text-title">{es.common.loadError}</p>
      <button
        type="button"
        onClick={() => void router.invalidate()}
        className="min-h-11 px-3 text-body text-accent"
      >
        {es.common.retry}
      </button>
    </main>
  )
}

// Pathless layout: every screen with the tab bar / sidebar lives under src/routes/_app/.
// All of them need a session: without one, go to /login and come back afterwards (UI_DESIGN §3).
export const Route = createFileRoute('/_app')({
  beforeLoad: async ({ context, location }) => {
    try {
      // Cached after the first check; a later 401 from any request is handled in main.tsx.
      await context.queryClient.ensureQueryData(sessionQuery)
    } catch (error) {
      if (isUnauthorized(error)) {
        throw redirect({ to: '/login', search: { next: location.href } })
      }
      throw error // offline or server error: errorComponent below
    }
  },
  component: AppShell,
  errorComponent: SessionCheckError,
})
