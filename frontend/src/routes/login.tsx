import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, createFileRoute, redirect, useNavigate } from '@tanstack/react-router'
import { Clock } from 'lucide-react'

import { ApiError, NetworkError, type User } from '../api/client'
import { logIn, sessionQuery } from '../api/session'
import { AppHeader, AuthLayout } from '../components/AuthLayout'
import { PrimaryButton } from '../components/Button'
import { DevSignIn } from '../components/DevSignIn'
import { FaceIdIcon } from '../components/icons/FaceIdIcon'
import { es } from '../i18n/es'
import { notify } from '../lib/notify'
import { isPasskeyCancelled } from '../lib/passkeys'
import { safeNextPath } from '../lib/redirect'

interface LoginSearch {
  /** Where to go after signing in (a path inside the app). */
  next?: string
  /** Set when a session ended while the app was in use: shows the notice card. */
  expired?: boolean
}

function loginErrorMessage(error: unknown): string {
  if (error instanceof NetworkError) return es.errors.offline
  if (error instanceof ApiError && error.code === 'rate_limited') return es.errors.rateLimited
  return es.login.failed
}

const LoginScreen = () => {
  const { next, expired } = Route.useSearch()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const signedIn = async (user: User) => {
    queryClient.setQueryData(sessionQuery.queryKey, user)
    await navigate({ href: next ?? '/', replace: true })
  }

  const login = useMutation({
    mutationFn: logIn,
    onSuccess: signedIn,
    onError: (error) => {
      if (isPasskeyCancelled(error)) return // closing the Face ID prompt is not an error
      notify.error(loginErrorMessage(error))
    },
  })

  return (
    <AuthLayout
      title={es.login.title}
      actions={
        <>
          <PrimaryButton
            icon={<FaceIdIcon />}
            busy={login.isPending}
            busyLabel={es.login.signingIn}
            onClick={() => login.mutate()}
          >
            {es.login.signIn}
          </PrimaryButton>
          <Link
            to="/recover"
            className="flex min-h-11 items-center self-center text-body text-accent"
          >
            {es.login.lostDevices}
          </Link>
          {/* Vite replaces import.meta.env.DEV with `false` in production builds, so this is dropped. */}
          {import.meta.env.DEV ? <DevSignIn onSignedIn={(user) => void signedIn(user)} /> : null}
        </>
      }
    >
      <AppHeader heading={es.appName} subtitle={es.login.tagline} />
      {expired ? (
        <div
          role="status"
          className="flex gap-2.5 rounded-card bg-surface px-3.5 py-3 tablet:bg-surface-2"
        >
          <Clock
            size={20}
            strokeWidth={1.8}
            aria-hidden="true"
            className="mt-px shrink-0 text-accent"
          />
          <span className="text-body">{es.login.sessionEnded}</span>
        </div>
      ) : null}
    </AuthLayout>
  )
}

// Full-screen flow without the tab bar (UI_DESIGN §4.14).
export const Route = createFileRoute('/login')({
  validateSearch: (search: Record<string, unknown>): LoginSearch => ({
    next: safeNextPath(search.next),
    expired: search.expired === true ? true : undefined,
  }),
  beforeLoad: async ({ context, search }) => {
    // Already signed in (e.g. a bookmarked /login): skip the screen.
    const user = await context.queryClient.ensureQueryData(sessionQuery).catch(() => undefined)
    if (user) throw redirect({ href: search.next ?? '/' })
  },
  component: LoginScreen,
})
