import { useQuery } from '@tanstack/react-query'
import { Link, Outlet, createFileRoute, useNavigate } from '@tanstack/react-router'
import { Plus } from 'lucide-react'

import { householdQuery } from '../../api/account'
import { incomesQuery, type Income } from '../../api/incomes'
import { sessionQuery } from '../../api/session'
import {
  CollapsedGroup,
  ListRow,
  ListSection,
  SectionError,
  SkeletonRows,
} from '../../components/List'
import { Screen } from '../../components/Screen'
import { es } from '../../i18n/es'
import { formatMoney, type DecimalString } from '../../lib/format'
import { recurrenceDetail } from '../../lib/recurrence'

const t = es.incomes

// Ingresos (UI_DESIGN §4.7), pushed from Más. The form sheets are child routes (/incomes/new,
// /incomes/:id) rendered over this list by <Outlet />.
const IncomesScreen = () => {
  const incomes = useQuery(incomesQuery)
  const household = useQuery(householdQuery)
  const me = useQuery(sessionQuery)
  const queries = [incomes, household, me]
  const ready = incomes.data && household.data && me.data

  return (
    <Screen
      title={t.title}
      back={{ to: '/more', label: es.nav.more }}
      actions={
        <Link
          to="/incomes/new"
          aria-label={t.add}
          className="flex size-11 items-center justify-center text-accent active:opacity-70"
        >
          <Plus size={24} strokeWidth={2} aria-hidden="true" />
        </Link>
      }
    >
      <p className="-mt-2 text-table text-ink-muted">{t.caption}</p>

      {ready ? (
        <IncomeGroups
          incomes={incomes.data}
          // "Tuyos" first, then the other person (if already registered).
          people={[
            { id: me.data.id, title: t.yours, noneCaption: t.noneYours },
            ...household.data.members
              .filter((member) => member.id !== me.data.id)
              .map((member) => ({
                id: member.id,
                title: member.display_name,
                noneCaption: t.noneTheirs,
              })),
          ]}
        />
      ) : (
        <ListSection>
          {queries.some((query) => query.isError) ? (
            <SectionError
              onRetry={() => {
                for (const query of queries) if (query.isError) void query.refetch()
              }}
            />
          ) : (
            <SkeletonRows count={3} />
          )}
        </ListSection>
      )}

      <Outlet />
    </Screen>
  )
}

interface Person {
  id: string
  title: string
  noneCaption: string
}

const IncomeGroups = ({ incomes, people }: { incomes: Income[]; people: Person[] }) => {
  if (incomes.length === 0) {
    return (
      <div className="flex flex-col items-center gap-3 py-12 text-center">
        <p className="text-title">{t.empty}</p>
        <Link
          to="/incomes/new"
          className="flex h-[50px] items-center rounded-control bg-accent px-6 text-title text-on-accent active:opacity-70"
        >
          {t.add}
        </Link>
      </div>
    )
  }

  const ended = incomes.filter((income) => income.is_ended)
  return (
    <>
      {people.map((person) => {
        const group = incomes.filter((income) => !income.is_ended && income.user_id === person.id)
        return group.length > 0 ? (
          <ListSection key={person.id} title={person.title}>
            {group.map((income) => (
              <IncomeRow key={income.id} income={income} />
            ))}
          </ListSection>
        ) : (
          <ListSection key={person.id} title={person.title} footer={person.noneCaption}>
            <p className="flex min-h-11 items-center px-4 text-body text-ink-muted">
              {t.noneRegistered}
            </p>
          </ListSection>
        )
      })}
      {ended.length > 0 ? (
        <CollapsedGroup title={es.recurrence.endedGroup(ended.length)}>
          {ended.map((income) => (
            <IncomeRow key={income.id} income={income} />
          ))}
        </CollapsedGroup>
      ) : null}
    </>
  )
}

const IncomeRow = ({ income }: { income: Income }) => {
  const navigate = useNavigate()
  const suffix = es.enums.amountSuffix[income.recurrence]
  return (
    <ListRow
      title={income.name}
      subtitle={recurrenceDetail(income)}
      value={
        <span className="flex flex-col items-end gap-px whitespace-nowrap tabular-nums">
          <span className="text-income">{formatMoney(income.amount as DecimalString)}</span>
          {suffix ? <span className="text-caption">{suffix}</span> : null}
        </span>
      }
      onClick={() => void navigate({ to: '/incomes/$incomeId', params: { incomeId: income.id } })}
    />
  )
}

export const Route = createFileRoute('/_app/incomes')({
  component: IncomesScreen,
})
