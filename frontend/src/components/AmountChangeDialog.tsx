import * as AlertDialog from '@radix-ui/react-alert-dialog'
import { useState } from 'react'

import { es } from '../i18n/es'
import { formatMoney, formatMonth, type DecimalString } from '../lib/format'
import type { AmountChangeRange } from '../lib/recurrence'
import { MonthRow } from './MonthRow'
import { Spinner } from './Spinner'

const t = es.amountChange

interface AmountChangeDialogProps {
  from: string
  to: string
  /** The months the new amount can start in. */
  range: AmountChangeRange
  /** The choice being saved: its button shows a spinner and everything is disabled. */
  saving: 'change' | 'correct' | null
  onChangeFrom: (month: string) => void
  onCorrect: () => void
  onCancel: () => void
}

/**
 * "¿Cambió el monto?" (UI_DESIGN §4.7), for Ingresos and Gastos fijos: a new amount from a month
 * on, keeping the old one as history, or a correction in place. Open while mounted.
 */
export const AmountChangeDialog = ({
  from,
  to,
  range,
  saving,
  onChangeFrom,
  onCorrect,
  onCancel,
}: AmountChangeDialogProps) => {
  const [month, setMonth] = useState(range.initial)
  const busy = saving !== null
  const rowClass =
    'flex min-h-11 w-full items-center justify-center gap-2 border-t border-line px-3 text-title font-normal text-accent active:bg-surface-2 disabled:opacity-40'

  return (
    <AlertDialog.Root open onOpenChange={(open) => !open && !busy && onCancel()}>
      <AlertDialog.Portal>
        <AlertDialog.Overlay className="fixed inset-0 animate-fade-in bg-black/40" />
        <AlertDialog.Content className="fixed top-1/2 left-1/2 w-[300px] -translate-x-1/2 -translate-y-1/2 animate-dialog-in overflow-hidden rounded-card bg-surface text-center text-ink shadow-float motion-reduce:animate-fade-in dark:bg-surface-2">
          <div className="flex flex-col gap-1 px-4 pt-5 pb-3">
            <AlertDialog.Title className="text-title">{t.title}</AlertDialog.Title>
            <AlertDialog.Description className="text-table text-ink-muted">
              {t.message(formatMoney(from as DecimalString), formatMoney(to as DecimalString))}
            </AlertDialog.Description>
          </div>
          <div className="mx-4 mb-4 overflow-hidden rounded-control bg-canvas dark:bg-surface">
            <MonthRow
              label={t.startingFrom}
              value={month}
              onChange={setMonth}
              min={range.min}
              max={range.max}
              disabled={busy}
            />
          </div>
          <button
            type="button"
            onClick={() => onChangeFrom(month)}
            disabled={busy}
            className={`${rowClass} font-semibold`}
          >
            {saving === 'change' ? <Spinner /> : null}
            {saving === 'change' ? es.common.saving : t.changeFrom(formatMonth(month))}
          </button>
          <button type="button" onClick={onCorrect} disabled={busy} className={rowClass}>
            {saving === 'correct' ? <Spinner /> : null}
            {saving === 'correct' ? es.common.saving : t.correct}
          </button>
          <AlertDialog.Cancel disabled={busy} className={rowClass}>
            {es.common.cancel}
          </AlertDialog.Cancel>
        </AlertDialog.Content>
      </AlertDialog.Portal>
    </AlertDialog.Root>
  )
}
