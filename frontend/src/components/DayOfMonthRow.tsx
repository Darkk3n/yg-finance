import { ChevronRight } from 'lucide-react'
import { useState, type Ref } from 'react'

import { es } from '../i18n/es'
import { Sheet } from './Sheet'

const DAYS = Array.from({ length: 31 }, (_, index) => index + 1)

interface DayOfMonthRowProps {
  label: string
  value: number | undefined
  onChange: (day: number) => void
  /** Set when invalid: the label turns red and the row points to the message (§5, §8). */
  errorId?: string
  disabled?: boolean
  ref?: Ref<HTMLButtonElement>
}

/**
 * A picker row for a day of the month (UI_DESIGN §5 "Day of month"): label, the day in
 * `ink-muted`, a chevron. Tapping opens a 7-column grid of 1–31 in a stacked sheet.
 */
export const DayOfMonthRow = ({
  label,
  value,
  onChange,
  errorId,
  disabled,
  ref,
}: DayOfMonthRowProps) => {
  const [open, setOpen] = useState(false)
  const invalid = errorId !== undefined

  return (
    <div className="pl-3.5 *:border-line not-first:*:border-t-[0.5px]">
      <button
        ref={ref}
        type="button"
        disabled={disabled}
        onClick={() => setOpen(true)}
        aria-haspopup="dialog"
        aria-describedby={errorId}
        className="flex min-h-11 w-full items-center gap-2 pr-3.5 text-left active:opacity-70 disabled:opacity-40"
      >
        <span className={`flex-1 text-body-lg ${invalid ? 'text-negative' : ''}`}>{label}</span>
        <span className="text-body-lg text-ink-muted tabular-nums">
          {value ?? es.common.choose}
        </span>
        <ChevronRight
          size={16}
          strokeWidth={1.8}
          aria-hidden="true"
          className="shrink-0 text-ink-muted"
        />
      </button>

      {open ? (
        <Sheet title={label} size="compact" onClose={() => setOpen(false)}>
          <div role="radiogroup" aria-label={label} className="grid grid-cols-7 gap-1">
            {DAYS.map((day) => {
              const selected = day === value
              return (
                <button
                  key={day}
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  onClick={() => {
                    onChange(day)
                    setOpen(false)
                  }}
                  className={`flex h-11 items-center justify-center rounded-full text-body-lg tabular-nums active:opacity-70 ${
                    selected ? 'bg-accent font-semibold text-on-accent' : 'text-ink'
                  }`}
                >
                  {day}
                </button>
              )
            })}
          </div>
          <p className="mt-3 px-1 text-caption text-ink-muted">{es.common.shortMonthDay}</p>
        </Sheet>
      ) : null}
    </div>
  )
}
