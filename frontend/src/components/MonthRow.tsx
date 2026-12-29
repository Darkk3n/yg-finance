import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useState, type Ref } from 'react'

import { es } from '../i18n/es'
import { formatMonth, formatMonthTitle } from '../lib/format'
import { currentMonth, monthYear, toIsoMonth } from '../lib/months'
import { PickerRow } from './PickerRow'

interface MonthRowProps {
  label: string
  /** "YYYY-MM"; null = "Sin fin" (only with `onClear`). */
  value: string | null
  onChange: (month: string) => void
  /** Makes the month optional: a "Sin fin" button at the bottom of the picker. */
  onClear?: () => void
  /** Months outside `min`–`max` (inclusive) can't be picked. */
  min?: string | null
  max?: string | null
  errorId?: string | undefined
  disabled?: boolean
  ref?: Ref<HTMLButtonElement>
}

/** A picker row for a month (UI_DESIGN §5 "Month"): "‹ 2027 ›" over a 3×4 grid of months. */
export const MonthRow = ({
  label,
  value,
  onChange,
  onClear,
  min = null,
  max = null,
  ...row
}: MonthRowProps) => {
  const [open, setOpen] = useState(false)

  return (
    <PickerRow
      label={label}
      value={value === null ? es.fields.noEnd : formatMonth(value)}
      open={open}
      onOpenChange={setOpen}
      {...row}
    >
      <MonthGrid
        label={label}
        value={value}
        min={min}
        max={max}
        onPick={(month) => {
          onChange(month)
          setOpen(false)
        }}
      />
      {onClear ? (
        <button
          type="button"
          aria-pressed={value === null}
          onClick={() => {
            onClear()
            setOpen(false)
          }}
          className={`mt-3 min-h-11 w-full rounded-control text-body-lg active:opacity-70 ${
            value === null ? 'bg-accent font-semibold text-on-accent' : 'text-accent'
          }`}
        >
          {es.fields.noEnd}
        </button>
      ) : null}
    </PickerRow>
  )
}

interface MonthGridProps {
  label: string
  value: string | null
  min: string | null
  max: string | null
  onPick: (month: string) => void
}

// Mounted when the picker opens, so it always starts at the selected month's year.
const MonthGrid = ({ label, value, min, max, onPick }: MonthGridProps) => {
  const thisMonth = currentMonth()
  const [year, setYear] = useState(() => {
    // With nothing selected: this year, or the closest one with months to pick.
    const start = value ?? (min !== null && min > thisMonth ? min : thisMonth)
    return monthYear(start)
  })
  const allowed = (month: string) =>
    (min === null || month >= min) && (max === null || month <= max)

  const arrow =
    'flex size-11 items-center justify-center text-accent active:opacity-70 disabled:opacity-40'

  return (
    <>
      <div className="mb-2 flex items-center justify-between">
        <button
          type="button"
          aria-label={es.fields.previousYear}
          disabled={min !== null && year <= monthYear(min)}
          onClick={() => setYear(year - 1)}
          className={arrow}
        >
          <ChevronLeft size={20} strokeWidth={1.8} aria-hidden="true" />
        </button>
        <span aria-live="polite" className="text-title tabular-nums">
          {year}
        </span>
        <button
          type="button"
          aria-label={es.fields.nextYear}
          disabled={max !== null && year >= monthYear(max)}
          onClick={() => setYear(year + 1)}
          className={arrow}
        >
          <ChevronRight size={20} strokeWidth={1.8} aria-hidden="true" />
        </button>
      </div>
      <div role="radiogroup" aria-label={label} className="grid grid-cols-3 gap-2">
        {es.dates.monthsShort.map((name, index) => {
          const month = toIsoMonth(year, index + 1)
          const selected = month === value
          return (
            <button
              key={month}
              type="button"
              role="radio"
              aria-checked={selected}
              aria-label={formatMonthTitle(month)}
              aria-current={month === thisMonth ? 'date' : undefined}
              disabled={!allowed(month)}
              onClick={() => onPick(month)}
              className={`h-11 rounded-control text-body-lg active:opacity-70 disabled:opacity-40 ${
                selected ? 'bg-accent font-semibold text-on-accent' : 'text-ink'
              } ${month === thisMonth && !selected ? 'ring-1 ring-accent ring-inset' : ''}`}
            >
              {name}
            </button>
          )
        })}
      </div>
    </>
  )
}
