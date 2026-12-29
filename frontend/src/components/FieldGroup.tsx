import type { InputHTMLAttributes, ReactNode, Ref } from 'react'

import { useCardBackground } from './Sheet'

export interface FieldError {
  /** The `id` the field's `aria-describedby` points to. */
  id: string
  message: string
}

/**
 * iOS grouped rows on a card (UI_DESIGN §5 "Form fields"), with the error messages of its
 * fields listed under the card.
 */
export const FieldGroup = ({
  children,
  errors = [],
}: {
  children: ReactNode
  errors?: FieldError[]
}) => {
  const background = useCardBackground()
  return (
    <div className="flex flex-col gap-1.5">
      <div className={`overflow-hidden rounded-card ${background}`}>{children}</div>
      {errors.map((error) => (
        <FieldErrorText key={error.id} {...error} />
      ))}
    </div>
  )
}

/** The message of an invalid field, under its card or control (§5). */
export const FieldErrorText = ({ id, message }: FieldError) => (
  <p id={id} className="px-3.5 text-caption text-negative">
    {message}
  </p>
)

interface TextFieldRowProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  /** Set when invalid: the label turns red and the input points to the message (§5, §8). */
  errorId?: string
  ref?: Ref<HTMLInputElement>
}

/** Label on the left, input on the right; separators inset 14 px between rows. */
export const TextFieldRow = ({
  label,
  errorId,
  readOnly,
  className = '',
  ...input
}: TextFieldRowProps) => {
  const invalid = errorId !== undefined
  return (
    <div className="pl-3.5 *:border-line not-first:*:border-t-[0.5px]">
      <label className="flex min-h-11 items-center gap-3 pr-3.5">
        <span className={`w-[92px] shrink-0 text-body-lg ${invalid ? 'text-negative' : ''}`}>
          {label}
        </span>
        <input
          readOnly={readOnly}
          aria-invalid={invalid || undefined}
          aria-describedby={errorId}
          className={`min-w-0 flex-1 bg-transparent text-body-lg outline-none placeholder:text-ink-muted ${readOnly ? 'text-ink-muted' : ''} ${className}`}
          {...input}
        />
      </label>
    </div>
  )
}
