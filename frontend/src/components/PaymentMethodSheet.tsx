import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useBlocker, useNavigate } from '@tanstack/react-router'
import { TriangleAlert } from 'lucide-react'
import { useEffect, useId, useRef, useState } from 'react'
import { Controller, useForm, useWatch } from 'react-hook-form'
import { z } from 'zod'

import { ApiError } from '../api/client'
import {
  createPaymentMethod,
  deletePaymentMethod,
  paymentMethodsQuery,
  updatePaymentMethod,
  type PaymentMethod,
  type PaymentMethodUpdate,
} from '../api/paymentMethods'
import { es } from '../i18n/es'
import { errorMessage } from '../lib/errors'
import { formatShortDate, todayIsoDate, toIsoDate, type CalendarDate } from '../lib/format'
import { notify } from '../lib/notify'
import { upcomingStatements, type PayHalf, type Statement } from '../lib/statements'
import { PrimaryButton } from './Button'
import { ConfirmDialog } from './ConfirmDialog'
import { DayOfMonthRow } from './DayOfMonthRow'
import { FieldGroup, TextFieldRow, type FieldError } from './FieldGroup'
import { NoticeDialog } from './NoticeDialog'
import { SegmentedControl } from './SegmentedControl'
import { Sheet, useCardBackground } from './Sheet'
import { Spinner } from './Spinner'

const t = es.paymentMethods
const NAME_MAX = 40 // payment_methods.name limit (API and UI_DESIGN §6)

const formSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, es.validation.nameRequired)
    .max(NAME_MAX, es.validation.tooLong(NAME_MAX)),
  kind: z.enum(['credit_card', 'store_card']),
  // No default on a new card: the user must pick (§4.10), so "missing" is the message.
  payHalf: z.literal([1, 2], { error: es.validation.payHalfRequired }),
  statementCutDay: z.number({ error: es.validation.cutDayRequired }).int().min(1).max(31),
  dueDay: z.number({ error: es.validation.dueDayRequired }).int().min(1).max(31),
})
type FormInput = z.input<typeof formSchema>
type FormValues = z.output<typeof formSchema>

const LIST = '/payment-methods'

/**
 * Nueva tarjeta / Editar tarjeta (UI_DESIGN §4.10): a sheet over the Tarjetas list. `card` is
 * the card being edited, or undefined for a new one.
 */
export const PaymentMethodSheet = ({ card }: { card?: PaymentMethod }) => {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const formId = useId()
  const errorIds = {
    name: useId(),
    payHalf: useId(),
    statementCutDay: useId(),
    dueDay: useId(),
  }
  const editing = card !== undefined

  const form = useForm<FormInput, unknown, FormValues>({
    resolver: zodResolver(formSchema),
    mode: 'onSubmit', // validate on save, then on every change (§5)
    defaultValues: card
      ? {
          name: card.name,
          kind: card.kind,
          payHalf: card.pay_half,
          statementCutDay: card.statement_cut_day,
          dueDay: card.due_day,
        }
      : { name: '', kind: 'credit_card' },
  })
  const { errors, dirtyFields } = form.formState

  // Leaving with edited fields asks first (§5): Cancelar, Escape, the browser back, links.
  // After a save, archive or delete the sheet closes without asking.
  const allowLeave = useRef(false)
  // Read when navigating, not during render. React Hook Form only tracks the formState values
  // render reads; render reads `dirtyFields`, so that is what this checks.
  const mustAsk = () => Object.keys(form.formState.dirtyFields).length > 0 && !allowLeave.current
  const blocker = useBlocker({
    shouldBlockFn: mustAsk,
    enableBeforeUnload: mustAsk,
    withResolver: true,
  })

  // ⌘/Ctrl + Enter saves the open form (§7).
  const formRef = useRef<HTMLFormElement>(null)
  useEffect(() => {
    function onKeyDown(event: globalThis.KeyboardEvent) {
      if (event.key === 'Enter' && (event.metaKey || event.ctrlKey)) {
        event.preventDefault()
        formRef.current?.requestSubmit()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  function close() {
    void navigate({ to: LIST })
  }

  async function finish(message: string) {
    await queryClient.invalidateQueries({ queryKey: paymentMethodsQuery.queryKey })
    notify.success(message)
    allowLeave.current = true
    close()
  }

  const save = useMutation({
    mutationFn: (values: FormValues) => {
      if (!card) {
        return createPaymentMethod({
          name: values.name,
          kind: values.kind,
          pay_half: values.payHalf,
          statement_cut_day: values.statementCutDay,
          due_day: values.dueDay,
        })
      }
      // PATCH sends only what changed (API.md §3).
      const changes: PaymentMethodUpdate = {}
      if (dirtyFields.name) changes.name = values.name
      if (dirtyFields.kind) changes.kind = values.kind
      if (dirtyFields.payHalf) changes.pay_half = values.payHalf
      if (dirtyFields.statementCutDay) changes.statement_cut_day = values.statementCutDay
      if (dirtyFields.dueDay) changes.due_day = values.dueDay
      return updatePaymentMethod(card.id, changes)
    },
    onSuccess: () => finish(t.saved),
    onError: (error) => {
      if (error instanceof ApiError && error.code === 'payment_method_name_taken') {
        form.setError('name', { message: t.nameTaken }, { shouldFocus: true })
      } else notify.error(errorMessage(error))
    },
  })

  const fieldError = (field: keyof typeof errorIds): FieldError[] => {
    const message = errors[field]?.message
    return message ? [{ id: errorIds[field], message }] : []
  }
  const invalidId = (field: keyof typeof errorIds) => (errors[field] ? errorIds[field] : undefined)

  const busy = save.isPending
  const cardBackground = useCardBackground()

  return (
    <Sheet title={editing ? t.editTitle : t.newTitle} onClose={close}>
      <form
        id={formId}
        noValidate
        ref={formRef}
        onSubmit={form.handleSubmit((values) => save.mutate(values))}
        className="flex flex-1 flex-col"
      >
        {/* A disabled fieldset disables every control in it while saving (§5). */}
        <fieldset disabled={busy} className="flex flex-1 flex-col gap-5">
          <FieldGroup errors={fieldError('name')}>
            <TextFieldRow
              label={t.name}
              placeholder={t.namePlaceholder}
              maxLength={NAME_MAX}
              autoComplete="off"
              enterKeyHint="done"
              errorId={invalidId('name')}
              {...form.register('name')}
            />
          </FieldGroup>

          <Controller
            control={form.control}
            name="kind"
            render={({ field }) => (
              <SegmentedControl
                label={t.kind}
                options={[
                  { value: 'credit_card', label: t.kinds.credit_card },
                  { value: 'store_card', label: t.kinds.store_card },
                ]}
                value={field.value}
                onChange={field.onChange}
                ref={field.ref}
              />
            )}
          />

          <div className="flex flex-col gap-1.5">
            <Controller
              control={form.control}
              name="payHalf"
              render={({ field }) => (
                <SegmentedControl<PayHalf>
                  label={t.payHalf}
                  options={[
                    { value: 1, label: t.payHalfOptions[1] },
                    { value: 2, label: t.payHalfOptions[2] },
                  ]}
                  value={field.value}
                  onChange={field.onChange}
                  errorId={invalidId('payHalf')}
                  ref={field.ref}
                />
              )}
            />
            {fieldError('payHalf').map((error) => (
              <p key={error.id} id={error.id} className="px-1 text-caption text-negative">
                {error.message}
              </p>
            ))}
          </div>

          <div className="flex flex-col gap-1.5">
            <FieldGroup errors={[...fieldError('statementCutDay'), ...fieldError('dueDay')]}>
              <Controller
                control={form.control}
                name="statementCutDay"
                render={({ field }) => (
                  <DayOfMonthRow
                    label={t.cutDay}
                    value={field.value}
                    onChange={field.onChange}
                    errorId={invalidId('statementCutDay')}
                    ref={field.ref}
                  />
                )}
              />
              <Controller
                control={form.control}
                name="dueDay"
                render={({ field }) => (
                  <DayOfMonthRow
                    label={t.dueDay}
                    value={field.value}
                    onChange={field.onChange}
                    errorId={invalidId('dueDay')}
                    ref={field.ref}
                  />
                )}
              />
            </FieldGroup>
            <p className="px-1 text-caption text-ink-muted">{t.daysCaption}</p>
          </div>

          <Preview control={form.control} cardBackground={cardBackground} />

          <div className="mt-auto flex flex-col gap-2 pt-2">
            <PrimaryButton type="submit" busy={busy} busyLabel={es.common.saving}>
              {editing ? es.common.saveChanges : es.common.save}
            </PrimaryButton>
            {editing ? (
              <p className="text-center text-caption text-ink-muted">{t.keepsPeriods}</p>
            ) : null}
          </div>
        </fieldset>
      </form>

      {card ? <CardActions card={card} disabled={busy} onDone={finish} /> : null}

      <ConfirmDialog
        open={blocker.status === 'blocked'}
        onOpenChange={(open) => !open && blocker.reset?.()}
        title={es.common.discardTitle}
        confirmLabel={es.common.discard}
        cancelLabel={es.common.keepEditing}
        destructive
        onConfirm={() => blocker.proceed?.()}
      />
    </Sheet>
  )
}

// ---- "Así se pagan tus compras" + "Pagarías tarde" (§4.10, DATA_MODEL §6.1) ---------------

function shortDate(date: CalendarDate, todayIso: string): string {
  return formatShortDate(toIsoDate(date), todayIso)
}

const Preview = ({
  control,
  cardBackground,
}: {
  control: ReturnType<typeof useForm<FormInput, unknown, FormValues>>['control']
  cardBackground: string
}) => {
  // useWatch re-renders only this component as the fields change.
  const [payHalf, statementCutDay, dueDay] = useWatch({
    control,
    name: ['payHalf', 'statementCutDay', 'dueDay'],
  })
  if (payHalf === undefined || statementCutDay === undefined || dueDay === undefined) {
    return null // shown once the quincena and both days are set
  }

  const todayIso = todayIsoDate()
  const statements = upcomingStatements({ payHalf, statementCutDay, dueDay }, todayIso)
  const late = statements.find((statement) => statement.late)
  const day = (date: CalendarDate) => shortDate(date, todayIso)

  return (
    <>
      <section className="flex flex-col gap-1.5">
        <h3 className="px-1 text-caption text-ink-muted">{t.previewTitle}</h3>
        <ul className={`overflow-hidden rounded-card ${cardBackground}`}>
          {statements.map((statement) => (
            <li key={toIsoDate(statement.closesOn)} className="pl-3.5">
              <div className="flex flex-col gap-px py-2 pr-3.5 [li:not(:first-child)>&]:border-t-[0.5px] [li:not(:first-child)>&]:border-line">
                <span className="text-body">
                  {t.previewRange(day(statement.from), day(statement.to))}
                </span>
                <span
                  className={`text-caption tabular-nums ${statement.late ? 'text-warning' : 'text-ink-muted'}`}
                >
                  {t.previewPaid(day(statement.paidOn), day(statement.dueOn))}
                </span>
              </div>
            </li>
          ))}
        </ul>
      </section>
      {late ? <LateWarning statement={late} payHalf={payHalf} day={day} /> : null}
    </>
  )
}

const LateWarning = ({
  statement,
  payHalf,
  day,
}: {
  statement: Statement
  payHalf: PayHalf
  day: (date: CalendarDate) => string
}) => {
  const otherHalf: PayHalf = payHalf === 1 ? 2 : 1
  return (
    // A warning only: Guardar stays enabled (§4.10).
    <div role="alert" className="flex gap-2.5 rounded-card bg-warning/12 px-3.5 py-3 text-ink">
      <TriangleAlert
        size={20}
        strokeWidth={1.8}
        aria-hidden="true"
        className="mt-px shrink-0 text-warning"
      />
      <span className="flex flex-col gap-0.5">
        <span className="text-body font-semibold">{t.lateTitle}</span>
        <span className="text-table">
          {t.lateMessage(day(statement.closesOn), day(statement.dueOn), day(statement.paidOn))}
          {statement.onTimeWithOtherHalf
            ? ` ${t.lateHint(otherHalf, day(statement.onTimeWithOtherHalf))}`
            : null}
        </span>
      </span>
    </div>
  )
}

// ---- Archivar / Reactivar / Eliminar (edit mode) ----------------------------------------

const CardActions = ({
  card,
  disabled,
  onDone,
}: {
  card: PaymentMethod
  disabled: boolean
  onDone: (message: string) => Promise<void>
}) => {
  const [confirmingDelete, setConfirmingDelete] = useState(false)
  const [blocked, setBlocked] = useState<{ title: string; message: string } | null>(null)

  const toggleActive = useMutation({
    mutationFn: () => updatePaymentMethod(card.id, { is_active: !card.is_active }),
    onSuccess: () => onDone(card.is_active ? t.archived : t.reactivated),
    onError: (error) => {
      if (error instanceof ApiError && error.code === 'payment_method_in_use') {
        const items = error.body?.details?.items
        const list = Array.isArray(items) ? items.join(', ') : ''
        setBlocked({ title: t.inUseTitle, message: t.inUseMessage(card.name, list) })
      } else notify.error(errorMessage(error))
    },
  })

  const remove = useMutation({
    mutationFn: () => deletePaymentMethod(card.id),
    onSuccess: () => onDone(t.deleted),
    onError: (error) => {
      setConfirmingDelete(false)
      if (error instanceof ApiError && error.code === 'payment_method_has_history') {
        setBlocked({ title: t.hasHistoryTitle, message: t.hasHistoryMessage })
      } else notify.error(errorMessage(error))
    },
  })

  const busy = disabled || toggleActive.isPending || remove.isPending
  const archiving = card.is_active

  return (
    <div className="flex flex-col items-center pt-1">
      {/* Accent, not red: archiving is reversible (§4.10). */}
      <button
        type="button"
        onClick={() => toggleActive.mutate()}
        disabled={busy}
        className="flex min-h-11 items-center gap-2 text-body-lg text-accent active:opacity-70 disabled:opacity-40"
      >
        {toggleActive.isPending ? <Spinner /> : null}
        {toggleActive.isPending
          ? archiving
            ? t.archiving
            : t.reactivating
          : archiving
            ? t.archive
            : t.reactivate}
      </button>
      {card.can_delete ? (
        <button
          type="button"
          onClick={() => setConfirmingDelete(true)}
          disabled={busy}
          className="min-h-11 text-body-lg text-negative active:opacity-70 disabled:opacity-40"
        >
          {t.delete}
        </button>
      ) : null}

      <ConfirmDialog
        open={confirmingDelete}
        onOpenChange={setConfirmingDelete}
        title={t.deleteConfirm(card.name)}
        message={t.deleteMessage}
        confirmLabel={es.common.delete}
        destructive
        busy={remove.isPending}
        busyLabel={t.deleting}
        onConfirm={() => remove.mutate()}
      />
      <NoticeDialog
        open={blocked !== null}
        onOpenChange={(open) => !open && setBlocked(null)}
        title={blocked?.title ?? ''}
        message={blocked?.message ?? ''}
      />
    </div>
  )
}
