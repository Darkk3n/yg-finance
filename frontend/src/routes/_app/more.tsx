import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { CreditCard, Tag, TrendingUp, UserRound } from 'lucide-react'
import { useState } from 'react'

import { categoriesQuery } from '../../api/categories'
import { NetworkError } from '../../api/client'
import { incomesQuery } from '../../api/incomes'
import { paymentMethodsQuery } from '../../api/paymentMethods'
import { logOut } from '../../api/session'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { ListRow, ListSection } from '../../components/List'
import { Screen } from '../../components/Screen'
import { es } from '../../i18n/es'
import { notify } from '../../lib/notify'

// Más (UI_DESIGN §4.11). Planeación gets Gastos fijos and Meses sin intereses with those screens
// (step 4); Presupuestos and Gasolina in steps 7–8.
const MoreScreen = () => {
  // Counts on the right of the rows; on error they are just left out (§4.11).
  const cards = useQuery(paymentMethodsQuery)
  const categories = useQuery(categoriesQuery)
  const activeCards = cards.data?.filter((card) => card.is_active).length
  const incomes = useQuery(incomesQuery)
  const activeIncomes = incomes.data?.filter((income) => !income.is_ended).length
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
      <ListSection title={es.more.planning}>
        <ListRow icon={TrendingUp} title={es.incomes.title} value={activeIncomes} to="/incomes" />
      </ListSection>

      <ListSection title={es.more.settings}>
        <ListRow
          icon={CreditCard}
          title={es.paymentMethods.title}
          value={activeCards}
          to="/payment-methods"
        />
        <ListRow
          icon={Tag}
          title={es.categories.title}
          value={categories.data?.length}
          to="/categories"
        />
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

      <p className="text-center text-caption text-ink-muted">{es.more.version(__APP_VERSION__)}</p>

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
