// The Ingreso form's rules and what it sends (UI_DESIGN §4.7), apart from the component so they
// can be tested.
import { z } from 'zod'

import type { Income } from '../api/incomes'
import { es } from '../i18n/es'
import { isPositiveAmount, parseAmount } from './money'
import { recurrenceFields, type RecurrenceFields } from './recurrence'

export const NAME_MAX = 40 // UI_DESIGN §6 limits, same as the API's
export const NOTES_MAX = 500

export const incomeFormSchema = z
  .object({
    // The field keeps the canonical "18500.00"; text that isn't an amount stays as typed.
    amount: z
      .string()
      .refine((text) => text.trim() === '' || parseAmount(text) !== null, {
        error: es.validation.amountInvalid,
        abort: true,
      })
      .refine(isPositiveAmount, es.validation.amountRequired),
    name: z
      .string()
      .trim()
      .min(1, es.validation.nameRequired)
      .max(NAME_MAX, es.validation.tooLong(NAME_MAX)),
    userId: z.string(),
    recurrence: z.enum(['every_pay_period', 'monthly', 'one_time']),
    payHalf: z.literal([1, 2]).optional(),
    startMonth: z.string(),
    endMonth: z.string().nullable(),
    notes: z.string().trim().max(NOTES_MAX, es.validation.tooLong(NOTES_MAX)),
  })
  // `when`: check these even if another field failed, so one save shows every error.
  .refine((form) => form.recurrence === 'every_pay_period' || form.payHalf !== undefined, {
    path: ['payHalf'],
    error: es.validation.receivedHalfRequired,
    when: () => true,
  })
  .refine(
    (form) =>
      form.recurrence === 'one_time' || form.endMonth === null || form.endMonth >= form.startMonth,
    { path: ['endMonth'], error: es.validation.endBeforeStart, when: () => true },
  )

export type IncomeFormInput = z.input<typeof incomeFormSchema>
export type IncomeFormValues = z.output<typeof incomeFormSchema>

export interface IncomeBody extends RecurrenceFields {
  user_id: string
  name: string
  amount: string
  notes: string | null
}

export function incomeBody(values: IncomeFormValues): IncomeBody {
  return {
    user_id: values.userId,
    name: values.name,
    amount: parseAmount(values.amount) ?? values.amount,
    ...recurrenceFields(values),
    notes: values.notes || null,
  }
}

export function newIncomeForm(userId: string, thisMonth: string): IncomeFormInput {
  return {
    amount: '',
    name: '',
    userId,
    recurrence: 'every_pay_period',
    startMonth: thisMonth,
    endMonth: null,
    notes: '',
  }
}

export function editIncomeForm(income: Income): IncomeFormInput {
  return {
    amount: income.amount,
    name: income.name,
    userId: income.user_id,
    recurrence: income.recurrence,
    ...(income.pay_half === null ? {} : { payHalf: income.pay_half }),
    startMonth: income.start_month,
    // A one-time item is stored as ending the month it starts; that isn't a Hasta anyone chose.
    endMonth: income.recurrence === 'one_time' ? null : income.end_month,
    notes: income.notes ?? '',
  }
}
