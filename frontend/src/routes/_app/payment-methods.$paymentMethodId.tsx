import { useQuery } from '@tanstack/react-query'
import { createFileRoute, useNavigate } from '@tanstack/react-router'

import { paymentMethodsQuery } from '../../api/paymentMethods'
import { SectionError, SkeletonRows } from '../../components/List'
import { PaymentMethodSheet } from '../../components/PaymentMethodSheet'
import { Sheet, useCardBackground } from '../../components/Sheet'
import { es } from '../../i18n/es'

const t = es.paymentMethods

const EditPaymentMethod = () => {
  const { paymentMethodId } = Route.useParams()
  // The list under the sheet already has every card, archived ones included.
  const cards = useQuery(paymentMethodsQuery)
  const card = cards.data?.find((item) => item.id === paymentMethodId)

  // `key`: a different card (or the same one reloaded) starts a fresh form.
  if (card) return <PaymentMethodSheet key={card.id} card={card} />
  return <PlaceholderSheet state={cards.isPending ? 'loading' : cards.isError ? 'error' : 'gone'} />
}

/** While the list loads, if it fails, or when the card doesn't exist (deleted elsewhere). */
const PlaceholderSheet = ({ state }: { state: 'loading' | 'error' | 'gone' }) => {
  const navigate = useNavigate()
  const cards = useQuery(paymentMethodsQuery)
  const background = useCardBackground()
  return (
    <Sheet title={t.editTitle} onClose={() => void navigate({ to: '/payment-methods' })}>
      {state === 'gone' ? (
        <p className="py-8 text-center text-body text-ink-muted">{t.notFound}</p>
      ) : (
        <div className={`overflow-hidden rounded-card ${background}`}>
          {state === 'loading' ? (
            <SkeletonRows count={4} />
          ) : (
            <SectionError onRetry={() => void cards.refetch()} />
          )}
        </div>
      )}
    </Sheet>
  )
}

// Editar tarjeta (UI_DESIGN §4.10): a sheet over the Tarjetas list (its parent route).
export const Route = createFileRoute('/_app/payment-methods/$paymentMethodId')({
  component: EditPaymentMethod,
})
