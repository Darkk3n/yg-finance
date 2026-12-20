import * as AlertDialog from '@radix-ui/react-alert-dialog'
import { useId, useRef, useState, type FormEvent } from 'react'

import { es } from '../i18n/es'
import { Spinner } from './Spinner'

interface TextFieldDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  /** The field's accessible name (the dialog shows no visible label, like an iOS alert). */
  label: string
  initialValue: string
  maxLength: number
  /** Shown under the field when it's saved empty. */
  requiredMessage: string
  /** Gets the trimmed value. The parent closes the dialog once it's saved. */
  onSave: (value: string) => void
  busy?: boolean
  /** Defaults to "Guardar" / "Guardando…". */
  saveLabel?: string
  busyLabel?: string
  /** Input attributes for the kind of value (e.g. an email). */
  inputType?: 'text' | 'email'
  /** A destructive action between Guardar and Cancelar (e.g. "Eliminar llave de acceso"). */
  destructiveAction?: { label: string; onClick: () => void }
  /** An error from the server for this field (e.g. "Ya existe…"), shown under it. */
  error?: string
  /** Called when the user edits the field, so the parent can clear `error`. */
  onEdit?: () => void
}

/**
 * One-field edit (UI_DESIGN §5 "Dialog": renames): iOS alert with a text field, Guardar first and
 * Cancelar last. The field is filled in and selected on open.
 */
export const TextFieldDialog = (props: TextFieldDialogProps) => {
  const { open, onOpenChange, busy = false } = props
  return (
    <AlertDialog.Root open={open} onOpenChange={(next) => !busy && onOpenChange(next)}>
      <AlertDialog.Portal>
        <AlertDialog.Overlay className="fixed inset-0 animate-fade-in bg-black/40" />
        {/* Content unmounts when closed, so the field starts from initialValue on every open. */}
        <DialogBody {...props} busy={busy} />
      </AlertDialog.Portal>
    </AlertDialog.Root>
  )
}

const DialogBody = ({
  title,
  label,
  initialValue,
  maxLength,
  requiredMessage,
  onSave,
  busy,
  saveLabel = es.common.save,
  busyLabel = es.common.saving,
  inputType = 'text',
  destructiveAction,
  error: serverError,
  onEdit,
}: TextFieldDialogProps & { busy: boolean }) => {
  const [value, setValue] = useState(initialValue)
  const [localError, setError] = useState<string | null>(null)
  const error = localError ?? serverError ?? null
  const inputRef = useRef<HTMLInputElement>(null)
  const formId = useId()
  const errorId = useId()

  const rowClass =
    'flex min-h-11 w-full items-center justify-center gap-2 border-t border-line text-title font-normal active:bg-surface-2 disabled:opacity-40'

  function submit(event: FormEvent) {
    event.preventDefault()
    const trimmed = value.trim()
    if (!trimmed) {
      setError(requiredMessage)
      inputRef.current?.focus()
      return
    }
    onSave(trimmed)
  }

  return (
    <AlertDialog.Content
      aria-describedby={undefined}
      onOpenAutoFocus={(event) => {
        event.preventDefault() // Radix would focus Cancelar; the field is what the user wants
        inputRef.current?.select()
      }}
      className="fixed top-1/2 left-1/2 w-[300px] -translate-x-1/2 -translate-y-1/2 animate-dialog-in overflow-hidden rounded-card bg-surface text-center shadow-float motion-reduce:animate-fade-in dark:bg-surface-2"
    >
      <form id={formId} noValidate onSubmit={submit} className="flex flex-col gap-3 px-4 pt-5 pb-4">
        <AlertDialog.Title className="text-title">{title}</AlertDialog.Title>
        <div className="flex flex-col gap-1 text-left">
          <input
            ref={inputRef}
            value={value}
            onChange={(event) => {
              setValue(event.target.value)
              setError(null)
              onEdit?.()
            }}
            aria-label={label}
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? errorId : undefined}
            aria-required="true"
            maxLength={maxLength}
            type={inputType}
            {...(inputType === 'email'
              ? {
                  inputMode: 'email',
                  autoCapitalize: 'none',
                  autoCorrect: 'off',
                  spellCheck: false,
                }
              : {})}
            enterKeyHint="done"
            disabled={busy}
            className={`h-9 w-full rounded-[8px] border-[0.5px] bg-surface-2 px-2.5 text-body text-ink outline-none focus-visible:ring-2 focus-visible:ring-accent dark:bg-surface ${error ? 'border-negative' : 'border-line'}`}
          />
          {error ? (
            <p id={errorId} className="text-caption text-negative">
              {error}
            </p>
          ) : null}
        </div>
      </form>
      <button
        type="submit"
        form={formId}
        disabled={busy}
        className={`${rowClass} font-semibold text-accent`}
      >
        {busy ? <Spinner /> : null}
        {busy ? busyLabel : saveLabel}
      </button>
      {destructiveAction ? (
        <button
          type="button"
          onClick={destructiveAction.onClick}
          disabled={busy}
          className={`${rowClass} text-negative`}
        >
          {destructiveAction.label}
        </button>
      ) : null}
      <AlertDialog.Cancel disabled={busy} className={`${rowClass} text-accent`}>
        {es.common.cancel}
      </AlertDialog.Cancel>
    </AlertDialog.Content>
  )
}
