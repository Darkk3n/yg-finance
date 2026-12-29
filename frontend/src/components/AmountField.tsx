import { useId, useState, type Ref } from 'react'
import { flushSync } from 'react-dom'

import { es } from '../i18n/es'
import { displayAmount, editableAmount, parseAmount } from '../lib/money'
import { FieldErrorText } from './FieldGroup'

interface AmountFieldProps {
  /** The canonical amount ("18500.00"), "" when empty, or the text typed when it isn't one. */
  value: string
  onChange: (value: string) => void
  onBlur?: () => void
  error?: string | undefined
  /** Defaults to "Monto". */
  label?: string
  ref?: Ref<HTMLInputElement>
}

/**
 * The large centered amount of a form (UI_DESIGN §5 "Amount field"). Shows what is typed while
 * focused and "$1,234.50" otherwise. The form only ever sees the canonical value, so focusing the
 * field, or typing the same amount again, doesn't count as a change.
 */
export const AmountField = ({
  value,
  onChange,
  onBlur,
  error,
  label = es.fields.amount,
  ref,
}: AmountFieldProps) => {
  const id = useId()
  const errorId = useId()
  // The text being typed; null while the field isn't focused.
  const [draft, setDraft] = useState<string | null>(null)

  return (
    <div className="flex flex-col items-center gap-0.5 text-center">
      <label htmlFor={id} className={`text-caption ${error ? 'text-negative' : 'text-ink-muted'}`}>
        {label}
      </label>
      <input
        id={id}
        ref={ref}
        type="text"
        inputMode="decimal"
        enterKeyHint="next"
        autoComplete="off"
        placeholder={es.fields.amountPlaceholder}
        value={draft ?? displayAmount(value)}
        onFocus={(event) => {
          // Swapping "$18,500.00" for "18500" loses the selection, so typing would append to it.
          // Render the new text now, then select it: typing replaces the amount.
          const input = event.currentTarget
          flushSync(() => setDraft(editableAmount(value)))
          input.select()
        }}
        onChange={(event) => {
          setDraft(event.target.value)
          onChange(parseAmount(event.target.value) ?? event.target.value)
        }}
        onBlur={() => {
          setDraft(null)
          onBlur?.()
        }}
        aria-required="true"
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? errorId : undefined}
        className="w-full rounded-control bg-transparent text-center text-[2rem] leading-[calc(40rem/17)] font-bold tabular-nums placeholder:text-ink-muted"
      />
      {error ? <FieldErrorText id={errorId} message={error} /> : null}
    </div>
  )
}
