// Incomes ("ingresos", UI_DESIGN §4.7): `/api/incomes`.
import { queryOptions } from '@tanstack/react-query'

import { api, unwrap } from './client'
import type { components } from './schema.gen'

export type Income = components['schemas']['IncomeRead']
export type IncomeCreate = components['schemas']['IncomeCreate']
export type IncomeUpdate = components['schemas']['IncomeUpdate']

/** Every income of the household by name, ended ones included; replaced amounts are not here. */
export const incomesQuery = queryOptions({
  queryKey: ['incomes'],
  queryFn: async () => (await unwrap(api.GET('/api/incomes'))).items,
})

/** Its earlier amounts, newest first. Under `['incomes']`, so invalidating that covers both. */
export const incomeHistoryQuery = (id: string) =>
  queryOptions({
    queryKey: ['incomes', id, 'history'],
    queryFn: async () =>
      (
        await unwrap(
          api.GET('/api/incomes/{income_id}/history', { params: { path: { income_id: id } } }),
        )
      ).items,
  })

export function createIncome(body: IncomeCreate): Promise<Income> {
  return unwrap(api.POST('/api/incomes', { body }))
}

/** Only the fields sent change. Sending `amount` corrects it in place, with no history. */
export function updateIncome(id: string, body: IncomeUpdate): Promise<Income> {
  return unwrap(
    api.PATCH('/api/incomes/{income_id}', { params: { path: { income_id: id } }, body }),
  )
}

/** A new amount from `effectiveMonth` on: a new row replaces this one, which becomes history. */
export function changeIncomeAmount(
  id: string,
  amount: string,
  effectiveMonth: string,
): Promise<Income> {
  return unwrap(
    api.POST('/api/incomes/{income_id}/amount-changes', {
      params: { path: { income_id: id } },
      body: { amount, effective_month: effectiveMonth },
    }),
  )
}

/** Deletes the income with its whole history. */
export async function deleteIncome(id: string): Promise<void> {
  await unwrap(api.DELETE('/api/incomes/{income_id}', { params: { path: { income_id: id } } }))
}
