import { useQuery } from '@tanstack/react-query'
import { Link, Outlet, createFileRoute, useNavigate } from '@tanstack/react-router'
import { ChevronRight, Plus } from 'lucide-react'
import { useState } from 'react'

import { paymentMethodsQuery, type PaymentMethod } from '../../api/paymentMethods'
import { ListRow, ListSection, SectionError, SkeletonRows } from '../../components/List'
import { Screen } from '../../components/Screen'
import { es } from '../../i18n/es'

const t = es.paymentMethods

function cardDetail(card: PaymentMethod): string {
  return t.rowDetail(t.kinds[card.kind], card.statement_cut_day, card.due_day)
}

// Tarjetas (UI_DESIGN §4.10), pushed from Más. The form sheets are child routes
// (/payment-methods/new, /payment-methods/:id) rendered over this list by <Outlet />.
const PaymentMethodsScreen = () => {
  const cards = useQuery(paymentMethodsQuery)

  return (
    <Screen
      title={t.title}
      back={{ to: '/more', label: es.nav.more }}
      actions={
        <Link
          to="/payment-methods/new"
          aria-label={t.add}
          className="flex size-11 items-center justify-center text-accent active:opacity-70"
        >
          <Plus size={24} strokeWidth={2} aria-hidden="true" />
        </Link>
      }
    >
      <p className="-mt-2 text-table text-ink-muted">{t.caption}</p>

      {cards.isPending ? (
        <ListSection>
          <SkeletonRows count={3} />
        </ListSection>
      ) : null}
      {cards.isError ? (
        <ListSection>
          <SectionError onRetry={() => void cards.refetch()} />
        </ListSection>
      ) : null}
      {cards.data ? <CardGroups cards={cards.data} /> : null}

      <Outlet />
    </Screen>
  )
}

const CardGroups = ({ cards }: { cards: PaymentMethod[] }) => {
  const active = cards.filter((card) => card.is_active)
  const archived = cards.filter((card) => !card.is_active)

  if (cards.length === 0) {
    // Empty state (§5): one title line and the action, centered.
    return (
      <div className="flex flex-col items-center gap-3 py-12 text-center">
        <p className="text-title">{t.empty}</p>
        <Link
          to="/payment-methods/new"
          className="flex h-[50px] items-center rounded-control bg-accent px-6 text-title text-on-accent active:opacity-70"
        >
          {t.add}
        </Link>
      </div>
    )
  }

  return (
    <>
      {([1, 2] as const).map((half) => {
        // The API already orders by quincena then name; this only splits the list.
        const group = active.filter((card) => card.pay_half === half)
        return group.length > 0 ? (
          <ListSection key={half} title={t.groups[half]}>
            {group.map((card) => (
              <CardRow key={card.id} card={card} />
            ))}
          </ListSection>
        ) : null
      })}
      {archived.length > 0 ? <ArchivedGroup cards={archived} /> : null}
    </>
  )
}

const CardRow = ({ card }: { card: PaymentMethod }) => {
  const navigate = useNavigate()
  return (
    <ListRow
      title={card.name}
      subtitle={cardDetail(card)}
      onClick={() =>
        void navigate({
          to: '/payment-methods/$paymentMethodId',
          params: { paymentMethodId: card.id },
        })
      }
    />
  )
}

/** "Archivadas (n)": collapsed at the bottom; expanding shows the archived cards (§4.10). */
const ArchivedGroup = ({ cards }: { cards: PaymentMethod[] }) => {
  const [expanded, setExpanded] = useState(false)
  return (
    <ListSection>
      <button
        type="button"
        aria-expanded={expanded}
        onClick={() => setExpanded(!expanded)}
        className="flex min-h-11 w-full items-center justify-between px-4 text-body text-ink active:bg-surface-2"
      >
        {t.archivedGroup(cards.length)}
        <ChevronRight
          size={16}
          strokeWidth={1.8}
          aria-hidden="true"
          className={`text-ink-muted transition-transform duration-200 motion-reduce:transition-none ${expanded ? 'rotate-90' : ''}`}
        />
      </button>
      {expanded ? cards.map((card) => <CardRow key={card.id} card={card} />) : null}
    </ListSection>
  )
}

export const Route = createFileRoute('/_app/payment-methods')({
  component: PaymentMethodsScreen,
})
