import type { QueryClient } from '@tanstack/react-query'
import { Outlet, createRootRouteWithContext } from '@tanstack/react-router'
import { Toaster } from 'sonner'

export interface RouterContext {
  queryClient: QueryClient
}

const RootLayout = () => {
  return (
    <>
      <Outlet />
      {/* One Toaster for the whole app (UI_DESIGN §5): top center, one toast at a time. */}
      <Toaster
        position="top-center"
        visibleToasts={1}
        swipeDirections={['top']}
        offset={{ top: 'calc(env(safe-area-inset-top) + 8px)' }}
        mobileOffset={{ top: 'calc(env(safe-area-inset-top) + 8px)' }}
      />
    </>
  )
}

export const Route = createRootRouteWithContext<RouterContext>()({
  component: RootLayout,
})
