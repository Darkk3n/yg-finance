import { ChevronRight } from 'lucide-react'
import type { ReactNode, Ref } from 'react'

import { Sheet } from './Sheet'

export interface PickerRowProps {
  label: string
  /** The current value, or a hint ("Elegir", "Sin fin"). */
  value: ReactNode
  /** The picker is controlled by the row's owner, which closes it once something is chosen. */
  open: boolean
  onOpenChange: (open: boolean) => void
  /** Set when invalid: the label turns red and the row points to the message (§5, §8). */
  errorId?: string | undefined
  disabled?: boolean | undefined
  ref?: Ref<HTMLButtonElement> | undefined
  /** What the picker shows, in a compact sheet. */
  children: ReactNode
}

/**
 * A row of a `FieldGroup` that opens a picker (UI_DESIGN §5 "Picker row"): label, current value in
 * `ink-muted`, chevron. The base of `DayOfMonthRow`, `MonthRow` and `CategoryRow`.
 */
export const PickerRow = ({
  label,
  value,
  open,
  onOpenChange,
  errorId,
  disabled,
  ref,
  children,
}: PickerRowProps) => {
  const invalid = errorId !== undefined
  return (
    <div className="pl-3.5 *:border-line not-first:*:border-t-[0.5px]">
      <button
        ref={ref}
        type="button"
        disabled={disabled}
        onClick={() => onOpenChange(true)}
        aria-haspopup="dialog"
        aria-describedby={errorId}
        className="flex min-h-11 w-full items-center gap-2 pr-3.5 text-left active:opacity-70 disabled:opacity-40"
      >
        <span className={`flex-1 text-body-lg ${invalid ? 'text-negative' : ''}`}>{label}</span>
        <span className="min-w-0 truncate text-body-lg text-ink-muted tabular-nums">{value}</span>
        <ChevronRight
          size={16}
          strokeWidth={1.8}
          aria-hidden="true"
          className="shrink-0 text-ink-muted"
        />
      </button>

      {open ? (
        <Sheet title={label} size="compact" onClose={() => onOpenChange(false)}>
          {children}
        </Sheet>
      ) : null}
    </div>
  )
}
