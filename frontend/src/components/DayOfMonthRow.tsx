import { useState, type Ref } from 'react'

import { es } from '../i18n/es'
import { PickerRow } from './PickerRow'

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
 * A picker row for a day of the month (UI_DESIGN §5 "Day of month"): a 7-column grid of 1–31 in a
 * stacked sheet.
 */
export const DayOfMonthRow = ({ label, value, onChange, ...row }: DayOfMonthRowProps) => {
  const [open, setOpen] = useState(false)

  return (
    <PickerRow
      label={label}
      value={value ?? es.common.choose}
      open={open}
      onOpenChange={setOpen}
      {...row}
    >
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
    </PickerRow>
  )
}
