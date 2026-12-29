import { describe, expect, it } from 'vitest'

import type { Income } from '../api/incomes'
import {
  editIncomeForm,
  incomeBody,
  incomeFormSchema,
  newIncomeForm,
  type IncomeBody,
  type IncomeFormInput,
} from './incomeForm'
import { changedFields } from './recurrence'

const income: Income = {
  id: 'i1',
  user_id: 'u1',
  name: 'Aguinaldo',
  amount: '18500.00',
  recurrence: 'one_time',
  pay_half: 1,
  start_month: '2026-12',
  end_month: '2026-12',
  notes: null,
  replaces_id: null,
  is_ended: false,
}

function changes(edits: Partial<IncomeFormInput>, saved: Income = income): Partial<IncomeBody> {
  const values = incomeFormSchema.parse({ ...editIncomeForm(saved), ...edits })
  return changedFields<IncomeBody>(saved, incomeBody(values))
}

function errorFields(form: IncomeFormInput): string[] {
  const result = incomeFormSchema.safeParse(form)
  return result.success ? [] : result.error.issues.map((issue) => String(issue.path[0]))
}

describe('what a PATCH sends', () => {
  it('nothing when nothing changed', () => {
    expect(changes({})).toEqual({})
    expect(changes({ amount: '18500' })).toEqual({})
  })

  it('clears the end when a one-time income starts repeating', () => {
    expect(changes({ recurrence: 'monthly' })).toEqual({ recurrence: 'monthly', end_month: null })
  })

  it('drops the half for every quincena', () => {
    expect(changes({ recurrence: 'every_pay_period' })).toEqual({
      recurrence: 'every_pay_period',
      pay_half: null,
      end_month: null,
    })
  })

  it('moves both months of a one-time income', () => {
    expect(changes({ startMonth: '2027-01' })).toEqual({
      start_month: '2027-01',
      end_month: '2027-01',
    })
  })

  it('clears emptied notes', () => {
    expect(changes({ notes: '  ' }, { ...income, notes: 'x' })).toEqual({ notes: null })
  })
})

describe('validation', () => {
  const blank = newIncomeForm('u1', '2026-12')

  it('reports every problem at once', () => {
    expect(errorFields({ ...blank, recurrence: 'monthly', endMonth: '2026-11' }).sort()).toEqual([
      'amount',
      'endMonth',
      'name',
      'payHalf',
    ])
  })

  it('needs no half for every quincena, and ignores Hasta for a one-time income', () => {
    expect(errorFields({ ...blank, amount: '1', name: 'x' })).toEqual([])
    expect(
      errorFields({
        ...blank,
        amount: '1',
        name: 'x',
        recurrence: 'one_time',
        payHalf: 2,
        endMonth: '2020-01',
      }),
    ).toEqual([])
  })
})
