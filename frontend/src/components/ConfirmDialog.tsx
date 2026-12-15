import * as AlertDialog from '@radix-ui/react-alert-dialog'

import { es } from '../i18n/es'
import { Spinner } from './Spinner'

interface ConfirmDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  message?: string
  confirmLabel: string
  /** Defaults to "Cancelar". */
  cancelLabel?: string
  /** Red text for destructive actions (never a filled red button, UI_DESIGN §5). */
  destructive?: boolean
  onConfirm: () => void
  /** While the action runs: spinner + `busyLabel`, both buttons disabled, can't be dismissed. */
  busy?: boolean
  busyLabel?: string
}

/**
 * iOS-style alert (UI_DESIGN §5 "Dialog"): centered, 300 px, title + optional message, buttons
 * stacked full width with the main action first and "Cancelar" last. Radix provides the focus
 * trap, `aria-modal`, Escape and focus return (§8).
 */
export const ConfirmDialog = ({
  open,
  onOpenChange,
  title,
  message,
  confirmLabel,
  cancelLabel = es.common.cancel,
  destructive = false,
  onConfirm,
  busy = false,
  busyLabel,
}: ConfirmDialogProps) => {
  const rowClass =
    'flex min-h-11 w-full items-center justify-center gap-2 border-t border-line text-title font-normal active:bg-surface-2 disabled:opacity-40'

  return (
    <AlertDialog.Root open={open} onOpenChange={(next) => !busy && onOpenChange(next)}>
      <AlertDialog.Portal>
        <AlertDialog.Overlay className="fixed inset-0 animate-fade-in bg-black/40" />
        <AlertDialog.Content
          className="fixed top-1/2 left-1/2 w-[300px] -translate-x-1/2 -translate-y-1/2 animate-dialog-in overflow-hidden rounded-card bg-surface text-center shadow-float motion-reduce:animate-fade-in dark:bg-surface-2"
          {...(message ? {} : { 'aria-describedby': undefined })}
        >
          <div className="flex flex-col gap-1 px-4 pt-5 pb-4">
            <AlertDialog.Title className="text-title">{title}</AlertDialog.Title>
            {message ? (
              <AlertDialog.Description className="text-table text-ink-muted">
                {message}
              </AlertDialog.Description>
            ) : null}
          </div>
          <button
            type="button"
            onClick={onConfirm}
            disabled={busy}
            className={`${rowClass} ${destructive ? 'text-negative' : 'font-semibold text-accent'}`}
          >
            {busy ? <Spinner /> : null}
            {busy && busyLabel ? busyLabel : confirmLabel}
          </button>
          <AlertDialog.Cancel disabled={busy} className={`${rowClass} text-accent`}>
            {cancelLabel}
          </AlertDialog.Cancel>
        </AlertDialog.Content>
      </AlertDialog.Portal>
    </AlertDialog.Root>
  )
}
