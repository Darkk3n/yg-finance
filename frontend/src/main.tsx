import { MutationCache, QueryCache, QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider, createRouter } from '@tanstack/react-router'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import { ApiError, isUnauthorized } from './api/client'
import { sessionQuery } from './api/session'
import './index.css'
import { applySystemTextSize } from './lib/textSize'
import { routeTree } from './routeTree.gen'

applySystemTextSize()

/**
 * A session that ends while the app is in use (UI_DESIGN §4.14): any 401 sends the user to
 * /login with the "Tu sesión terminó" notice, then back to where they were. Only when a session
 * was known: the first check (no cached user yet) is handled by the `_app` route's redirect.
 */
function handleSessionEnded(error: Error) {
  if (!isUnauthorized(error) || !queryClient.getQueryData(sessionQuery.queryKey)) return
  const next = router.state.location.href
  queryClient.clear()
  void router.navigate({ to: '/login', search: { next, expired: true }, replace: true })
}

// UI_DESIGN §7: refetch when a screen opens and when the app returns to the foreground;
// data already on screen stays visible while it refreshes.
const queryClient = new QueryClient({
  queryCache: new QueryCache({ onError: handleSessionEnded }),
  mutationCache: new MutationCache({ onError: handleSessionEnded }),
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      refetchOnWindowFocus: true,
      // Retry once on network or server errors; a 4xx won't change by asking again.
      retry: (failureCount, error) =>
        failureCount < 1 && !(error instanceof ApiError && error.status < 500),
    },
  },
})

const router = createRouter({
  routeTree,
  context: { queryClient },
  defaultPreload: 'intent',
  scrollRestoration: true,
})

// Makes route paths, params and search params type-checked across the app.
declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router
  }
}

const rootElement = document.getElementById('root')
if (!rootElement) throw new Error('Missing #root element')

createRoot(rootElement).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
)
