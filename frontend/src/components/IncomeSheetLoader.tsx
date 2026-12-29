import { useQuery } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'

import { householdQuery } from '../api/account'
import { incomesQuery } from '../api/incomes'
import { sessionQuery } from '../api/session'
import { es } from '../i18n/es'
import { IncomeSheet } from './IncomeSheet'
import { SectionError, SkeletonRows } from './List'
import { Sheet, useCardBackground } from './Sheet'

const t = es.incomes

/**
 * The Ingreso sheet once what it needs has loaded (instant from the list; not from a direct URL):
 * the household's people and, to edit, the income. No `incomeId`: a new one.
 */
export const IncomeSheetLoader = ({ incomeId }: { incomeId?: string }) => {
  const navigate = useNavigate()
  const me = useQuery(sessionQuery)
  const household = useQuery(householdQuery)
  const incomes = useQuery({ ...incomesQuery, enabled: incomeId !== undefined })
  const queries = incomeId === undefined ? [me, household] : [me, household, incomes]

  if (me.data && household.data) {
    const people = { me: me.data, members: household.data.members }
    if (incomeId === undefined) return <IncomeSheet {...people} />
    const income = incomes.data?.find((item) => item.id === incomeId)
    // `key`: another income starts a fresh form.
    if (income) return <IncomeSheet key={income.id} income={income} {...people} />
  }

  return (
    <Sheet
      title={incomeId === undefined ? t.newTitle : t.editTitle}
      onClose={() => void navigate({ to: '/incomes' })}
    >
      {queries.every((query) => query.data) ? (
        // Deleted, or replaced by an amount change, on another device.
        <p className="py-8 text-center text-body text-ink-muted">{t.notFound}</p>
      ) : (
        <Placeholder
          failed={queries.some((query) => query.isError)}
          onRetry={() => {
            for (const query of queries) if (query.isError) void query.refetch()
          }}
        />
      )}
    </Sheet>
  )
}

const Placeholder = ({ failed, onRetry }: { failed: boolean; onRetry: () => void }) => {
  const background = useCardBackground()
  return (
    <div className={`overflow-hidden rounded-card ${background}`}>
      {failed ? <SectionError onRetry={onRetry} /> : <SkeletonRows count={4} />}
    </div>
  )
}
