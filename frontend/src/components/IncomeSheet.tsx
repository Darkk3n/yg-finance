import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { useId, useState } from 'react'
import { Controller, useForm, useWatch, type FieldErrors } from 'react-hook-form'

import { ApiError, type User } from '../api/client'
import type { Household } from '../api/account'
import {
  changeIncomeAmount,
  createIncome,
  deleteIncome,
  incomeHistoryQuery,
  incomesQuery,
  updateIncome,
  type Income,
} from '../api/incomes'
import { es } from '../i18n/es'
import { errorMessage } from '../lib/errors'
import { formatMoney, type DecimalString } from '../lib/format'
import {
  editIncomeForm,
  incomeBody,
  incomeFormSchema,
  NAME_MAX,
  newIncomeForm,
  NOTES_MAX,
  type IncomeBody,
  type IncomeFormInput,
  type IncomeFormValues,
} from '../lib/incomeForm'
import { currentMonth } from '../lib/months'
import { notify } from '../lib/notify'
import {
  amountChangeRange,
  changedFields,
  monthRange,
  type AmountChangeRange,
  type RecurrenceKind,
} from '../lib/recurrence'
import type { PayHalf } from '../lib/statements'
import { AmountChangeDialog } from './AmountChangeDialog'
import { AmountField } from './AmountField'
import { PrimaryButton } from './Button'
import { ConfirmDialog } from './ConfirmDialog'
import { FieldErrorText, FieldGroup, TextFieldRow } from './FieldGroup'
import { SectionError, SkeletonRows } from './List'
import { MonthRow } from './MonthRow'
import { NotesField } from './NotesField'
import { SegmentedControl } from './SegmentedControl'
import { Sheet, useCardBackground } from './Sheet'
import { useFormSheet } from './useFormSheet'

const t = es.incomes

// Top to bottom, to focus the first invalid field (§5). React Hook Form would go by the order the
// fields were registered in, which differs: "Se recibe el" comes and goes.
const FIELD_ORDER = ['amount', 'name', 'payHalf', 'startMonth', 'endMonth', 'notes'] as const

interface IncomeSheetProps {
  /** The income being edited, or undefined for a new one. */
  income?: Income
  me: User
  members: Household['members']
}

/** How a save applies the amount: at once, or as a new row from a month on. */
interface SaveRequest {
  body: IncomeBody
  effectiveMonth?: string
}

/** Nuevo ingreso / Editar ingreso (UI_DESIGN §4.7): a sheet over the Ingresos list. */
export const IncomeSheet = ({ income, me, members }: IncomeSheetProps) => {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const ids = { name: useId(), payHalf: useId(), endMonth: useId() }
  // The income as it was when the sheet opened. A background refetch must not move the baseline:
  // a field the other person just changed would look like an edit made here, and be undone.
  const [saved] = useState(income)
  const [amountChange, setAmountChange] = useState<{
    body: IncomeBody
    range: AmountChangeRange
  } | null>(null)

  const form = useForm<IncomeFormInput, unknown, IncomeFormValues>({
    resolver: zodResolver(incomeFormSchema),
    mode: 'onSubmit', // validate on save, then on every change (§5)
    shouldFocusError: false, // onInvalid does it
    defaultValues: saved ? editIncomeForm(saved) : newIncomeForm(me.id, currentMonth()),
  })
  const { errors, dirtyFields } = form.formState
  const [recurrence, startMonth] = useWatch({
    control: form.control,
    name: ['recurrence', 'startMonth'],
  })
  const isDirty = Object.keys(dirtyFields).length > 0
  const { formRef, allowLeave, discardDialog } = useFormSheet({ isDirty: () => isDirty })

  function close() {
    return navigate({ to: '/incomes' })
  }

  // Close first, then refetch: after an amount change or a delete this id is no longer in the
  // list, and refetching under the open sheet would flash "ya no existe".
  async function finish(message: string) {
    allowLeave()
    await close()
    notify.success(message)
    void queryClient.invalidateQueries({ queryKey: incomesQuery.queryKey })
  }

  function onSaveError(error: unknown) {
    // Changed or deleted on the other person's device since this sheet opened.
    const outdated =
      error instanceof ApiError && (error.code === 'income_superseded' || error.status === 404)
    notify.error(outdated ? t.outdated : errorMessage(error))
    void queryClient.invalidateQueries({ queryKey: incomesQuery.queryKey })
  }

  const save = useMutation({
    mutationFn: async ({ body, effectiveMonth }: SaveRequest) => {
      if (!saved) {
        await createIncome(body)
        return
      }
      const { amount, ...others } = changedFields<IncomeBody>(saved, body)
      const inPlace = effectiveMonth === undefined && amount !== undefined ? { amount } : {}
      const patch = { ...others, ...inPlace }
      // The other fields go first: once the amount changes, this row is read-only history. If the
      // second request fails, saving again repeats the first one harmlessly.
      if (Object.keys(patch).length > 0) await updateIncome(saved.id, patch)
      if (effectiveMonth !== undefined) {
        await changeIncomeAmount(saved.id, body.amount, effectiveMonth)
      }
    },
    onSuccess: () => finish(t.saved),
    onError: onSaveError,
  })

  function onValid(values: IncomeFormValues) {
    if (save.isPending) return // ⌘Enter gets past the disabled fieldset
    const body = incomeBody(values)
    const range = saved && body.amount !== saved.amount ? amountChangeRange(body) : null
    if (range) setAmountChange({ body, range })
    else save.mutate({ body })
  }

  function onInvalid(invalid: FieldErrors<IncomeFormInput>) {
    const first = FIELD_ORDER.find((field) => invalid[field])
    if (first) form.setFocus(first)
  }

  const busy = save.isPending
  const other = members.find((member) => member.id !== me.id)

  return (
    <Sheet title={saved ? t.editTitle : t.newTitle} onClose={() => void close()}>
      <form
        noValidate
        ref={formRef}
        onSubmit={form.handleSubmit(onValid, onInvalid)}
        className="flex flex-1 flex-col"
      >
        <fieldset disabled={busy} className="flex min-w-0 flex-1 flex-col gap-5">
          <Controller
            control={form.control}
            name="amount"
            render={({ field }) => (
              <AmountField
                value={field.value}
                onChange={field.onChange}
                onBlur={field.onBlur}
                error={errors.amount?.message}
                ref={field.ref}
              />
            )}
          />

          <FieldGroup
            errors={errors.name?.message ? [{ id: ids.name, message: errors.name.message }] : []}
          >
            <TextFieldRow
              label={t.name}
              placeholder={t.namePlaceholder}
              maxLength={NAME_MAX}
              autoComplete="off"
              enterKeyHint="done"
              aria-required="true"
              {...(errors.name ? { errorId: ids.name } : {})}
              {...form.register('name')}
            />
          </FieldGroup>

          {/* Until the other person registers, there is nobody to choose. */}
          {other ? (
            <Controller
              control={form.control}
              name="userId"
              render={({ field }) => (
                <SegmentedControl
                  label={t.receivedBy}
                  options={[
                    { value: me.id, label: t.me },
                    { value: other.id, label: other.display_name },
                  ]}
                  value={field.value}
                  onChange={field.onChange}
                  ref={field.ref}
                />
              )}
            />
          ) : null}

          <Controller
            control={form.control}
            name="recurrence"
            render={({ field }) => (
              <SegmentedControl<RecurrenceKind>
                label={es.recurrence.label}
                options={(['every_pay_period', 'monthly', 'one_time'] as const).map((value) => ({
                  value,
                  label: es.enums.recurrence[value],
                }))}
                value={field.value}
                onChange={field.onChange}
                ref={field.ref}
              />
            )}
          />

          {recurrence !== 'every_pay_period' ? (
            <div className="flex flex-col gap-1.5">
              <Controller
                control={form.control}
                name="payHalf"
                render={({ field }) => (
                  <SegmentedControl<PayHalf>
                    label={t.payHalf}
                    options={[
                      { value: 1, label: es.enums.payHalf[1] },
                      { value: 2, label: es.enums.payHalf[2] },
                    ]}
                    value={field.value}
                    onChange={field.onChange}
                    {...(errors.payHalf ? { errorId: ids.payHalf } : {})}
                    ref={field.ref}
                  />
                )}
              />
              {errors.payHalf?.message ? (
                <FieldErrorText id={ids.payHalf} message={errors.payHalf.message} />
              ) : null}
            </div>
          ) : null}

          <FieldGroup
            errors={
              errors.endMonth?.message
                ? [{ id: ids.endMonth, message: errors.endMonth.message }]
                : []
            }
          >
            <Controller
              control={form.control}
              name="startMonth"
              render={({ field }) => (
                <MonthRow
                  label={recurrence === 'one_time' ? es.recurrence.month : es.recurrence.from}
                  value={field.value}
                  onChange={(month) => {
                    field.onChange(month)
                    // Hasta's rule depends on Desde: recheck it once it has been reported.
                    if (errors.endMonth) void form.trigger('endMonth')
                  }}
                  ref={field.ref}
                />
              )}
            />
            {recurrence !== 'one_time' ? (
              <Controller
                control={form.control}
                name="endMonth"
                render={({ field }) => (
                  <MonthRow
                    label={es.recurrence.to}
                    value={field.value}
                    onChange={field.onChange}
                    onClear={() => field.onChange(null)}
                    min={startMonth}
                    errorId={errors.endMonth ? ids.endMonth : undefined}
                    ref={field.ref}
                  />
                )}
              />
            ) : null}
          </FieldGroup>

          <Controller
            control={form.control}
            name="notes"
            render={({ field }) => (
              <NotesField
                value={field.value}
                onChange={field.onChange}
                maxLength={NOTES_MAX}
                error={errors.notes?.message}
                ref={field.ref}
              />
            )}
          />

          {saved?.replaces_id ? <History incomeId={saved.id} /> : null}

          <div className="mt-auto pt-2">
            <PrimaryButton type="submit" busy={busy} busyLabel={es.common.saving}>
              {saved ? es.common.saveChanges : es.common.save}
            </PrimaryButton>
          </div>
        </fieldset>
      </form>

      {saved ? (
        <DeleteIncome income={saved} disabled={busy} onDone={finish} onError={onSaveError} />
      ) : null}

      {/* Outside the <form>, so its buttons can't submit it. */}
      {saved && amountChange ? (
        <AmountChangeDialog
          from={saved.amount}
          to={amountChange.body.amount}
          range={amountChange.range}
          saving={!busy ? null : save.variables?.effectiveMonth ? 'change' : 'correct'}
          onChangeFrom={(effectiveMonth) =>
            save.mutate({ body: amountChange.body, effectiveMonth })
          }
          onCorrect={() => save.mutate({ body: amountChange.body })}
          onCancel={() => setAmountChange(null)}
        />
      ) : null}
      {discardDialog}
    </Sheet>
  )
}

/** Historial: one line per earlier amount with its months. */
const History = ({ incomeId }: { incomeId: string }) => {
  const history = useQuery(incomeHistoryQuery(incomeId))
  const background = useCardBackground()
  return (
    <section className="flex flex-col gap-1.5">
      <h3 className="px-1 text-caption text-ink-muted">{es.recurrence.history}</h3>
      <div className={`overflow-hidden rounded-card ${background}`}>
        {history.isPending ? <SkeletonRows count={1} /> : null}
        {history.isError ? <SectionError onRetry={() => void history.refetch()} /> : null}
        <ul>
          {history.data?.map((row) => (
            <li key={row.id} className="pl-3.5 *:border-line not-first:*:border-t-[0.5px]">
              <div className="flex min-h-11 items-center justify-between gap-3 pr-3.5 text-body tabular-nums">
                <span className="text-ink-muted">{monthRange(row.start_month, row.end_month)}</span>
                <span>{formatMoney(row.amount as DecimalString)}</span>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </section>
  )
}

const DeleteIncome = ({
  income,
  disabled,
  onDone,
  onError,
}: {
  income: Income
  disabled: boolean
  onDone: (message: string) => Promise<void>
  onError: (error: unknown) => void
}) => {
  const [confirming, setConfirming] = useState(false)
  const remove = useMutation({
    mutationFn: () => deleteIncome(income.id),
    onSuccess: () => onDone(t.deleted),
    onError: (error) => {
      setConfirming(false)
      onError(error)
    },
  })
  return (
    <div className="flex justify-center pt-1">
      <button
        type="button"
        onClick={() => setConfirming(true)}
        disabled={disabled || remove.isPending}
        className="min-h-11 px-3 text-body-lg text-negative active:opacity-70 disabled:opacity-40"
      >
        {t.delete}
      </button>
      <ConfirmDialog
        open={confirming}
        onOpenChange={setConfirming}
        title={t.deleteConfirm(income.name)}
        message={t.deleteMessage}
        confirmLabel={es.common.delete}
        destructive
        busy={remove.isPending}
        busyLabel={t.deleting}
        onConfirm={() => remove.mutate()}
      />
    </div>
  )
}
