import { useMutation, useQueryClient } from '@tanstack/react-query'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { CreditCard, UserRound } from 'lucide-react'
import { useState } from 'react'

import { NetworkError } from '../../api/client'
import { logOut } from '../../api/session'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { ListRow, ListSection } from '../../components/List'
import { Screen } from '../../components/Screen'
import { es } from '../../i18n/es'
import { notify } from '../../lib/notify'

const MoreScreen = () => {
  const [confirming, setConfirming] = useState(false)
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const logout = useMutation({
    mutationFn: logOut,
    onSuccess: async () => {
      // Drop everything cached for this user before showing the login screen.
      queryClient.clear()
      await navigate({ to: '/login', replace: true })
    },
    onError: (error) => {
      notify.error(error instanceof NetworkError ? es.errors.offline : es.errors.generic)
    },
  })

  return (
    <Screen title={es.nav.more}>
      <p className="text-ink-muted">{es.placeholder.comingInStep(3)}</p>

      <ListSection title={es.more.settings}>
        <ListRow icon={CreditCard} title={es.paymentMethods.title} to="/payment-methods" />
      </ListSection>

      <ListSection title={es.more.account}>
        <ListRow icon={UserRound} title={es.account.title} to="/account" />
      </ListSection>

      {/* UI_DESIGN §4.11: a separate card with a centered red button, confirmed first. */}
      <div className="overflow-hidden rounded-card bg-surface">
        <button
          type="button"
          onClick={() => setConfirming(true)}
          className="flex min-h-11 w-full items-center justify-center text-body text-negative active:bg-surface-2"
        >
          {es.account.logOut}
        </button>
      </div>

      <ConfirmDialog
        open={confirming}
        onOpenChange={setConfirming}
        title={es.account.logOutConfirm}
        confirmLabel={es.account.logOut}
        destructive
        busy={logout.isPending}
        busyLabel={es.account.loggingOut}
        onConfirm={() => logout.mutate()}
      />
    </Screen>
  )
}

export const Route = createFileRoute('/_app/more')({
  component: MoreScreen,
})
