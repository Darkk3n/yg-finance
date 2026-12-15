import { Link, createFileRoute } from '@tanstack/react-router'

import { Screen } from '../../components/Screen'
import { es } from '../../i18n/es'

type ExpenseGroup = 'cards' | 'cash'

const segments: { group: ExpenseGroup; label: string }[] = [
  { group: 'cards', label: es.expenses.groupCards },
  { group: 'cash', label: es.expenses.groupCash },
]

const ExpensesScreen = () => {
  const { group } = Route.useSearch()

  return (
    <Screen title={es.nav.expenses}>
      <div className="grid grid-cols-2 rounded-control bg-surface-2 p-0.5">
        {segments.map((segment) => (
          <Link
            key={segment.group}
            to="/expenses"
            search={{ group: segment.group }}
            replace
            aria-current={segment.group === group ? 'page' : undefined}
            className={
              segment.group === group
                ? 'flex h-8 items-center justify-center rounded-[8px] bg-surface text-body font-semibold shadow-sm'
                : 'flex h-8 items-center justify-center rounded-[8px] text-body'
            }
          >
            {segment.label}
          </Link>
        ))}
      </div>
      <p className="text-ink-muted">{es.placeholder.comingInStep(5)}</p>
    </Screen>
  )
}

// UI_DESIGN §3: the selected segment lives in the URL (?group=cards|cash).
// Anything else in the URL falls back to "cards", so `group` is always typed as ExpenseGroup.
export const Route = createFileRoute('/_app/expenses')({
  validateSearch: (search: Record<string, unknown>): { group: ExpenseGroup } => ({
    group: search.group === 'cash' ? 'cash' : 'cards',
  }),
  component: ExpensesScreen,
})
