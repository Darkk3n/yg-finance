import { useId, useState, type Ref } from 'react'

import { es } from '../i18n/es'
import { FieldErrorText } from './FieldGroup'
import { useCardBackground } from './Sheet'

interface NotesFieldProps {
  value: string
  onChange: (value: string) => void
  maxLength: number
  error?: string | undefined
  ref?: Ref<HTMLTextAreaElement>
}

/** Notas (UI_DESIGN §5): an "Agregar" row until there is something to write or show. */
export const NotesField = ({ value, onChange, maxLength, error, ref }: NotesFieldProps) => {
  const id = useId()
  const errorId = useId()
  const background = useCardBackground()
  const [adding, setAdding] = useState(false)
  const [hadNotes] = useState(value !== '')

  if (!adding && !hadNotes) {
    return (
      <button
        type="button"
        onClick={() => setAdding(true)}
        className={`flex min-h-11 w-full shrink-0 items-center justify-between rounded-card px-3.5 text-body-lg active:opacity-70 disabled:opacity-40 ${background}`}
      >
        {es.fields.notes}
        <span className="text-accent">{es.common.add}</span>
      </button>
    )
  }
  return (
    <div className="flex flex-col gap-1.5">
      <div className={`flex flex-col gap-1 rounded-card px-3.5 py-2.5 ${background}`}>
        <label htmlFor={id} className={`text-body-lg ${error ? 'text-negative' : ''}`}>
          {es.fields.notes}
        </label>
        <textarea
          id={id}
          ref={ref}
          // Focus follows the "Agregar" button the user just pressed.
          // eslint-disable-next-line jsx-a11y/no-autofocus
          autoFocus={adding}
          rows={3}
          value={value}
          maxLength={maxLength}
          onChange={(event) => onChange(event.target.value)}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
          className="[field-sizing:content] w-full resize-none bg-transparent text-body-lg outline-none"
        />
      </div>
      {error ? <FieldErrorText id={errorId} message={error} /> : null}
    </div>
  )
}
