import { useId, useRef, type KeyboardEvent, type Ref } from 'react'

export interface SegmentOption<T extends string | number> {
  value: T
  label: string
}

interface SegmentedControlProps<T extends string | number> {
  /** Shown above the control in `caption` size, and its accessible name. */
  label: string
  options: SegmentOption<T>[]
  /** `undefined`: nothing picked yet (e.g. "Se paga" on a new card). */
  value: T | undefined
  onChange: (value: T) => void
  /** Set when invalid: the label turns red and the group points to the message (§5, §8). */
  errorId?: string
  disabled?: boolean
  /** Focused by React Hook Form when this is the first invalid field. */
  ref?: Ref<HTMLButtonElement>
}

/**
 * iOS segmented control (UI_DESIGN §5): 2–4 options, the selected one raised. A radio group
 * for assistive tech: arrow keys move the selection, Tab enters at the selected option.
 */
export const SegmentedControl = <T extends string | number>({
  label,
  options,
  value,
  onChange,
  errorId,
  disabled,
  ref,
}: SegmentedControlProps<T>) => {
  const labelId = useId()
  const buttons = useRef<(HTMLButtonElement | null)[]>([])
  const selectedIndex = options.findIndex((option) => option.value === value)
  const invalid = errorId !== undefined

  function onKeyDown(event: KeyboardEvent, index: number) {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key]
    if (step === undefined) return
    event.preventDefault()
    const next = (index + step + options.length) % options.length
    onChange(options[next]!.value)
    buttons.current[next]?.focus()
  }

  return (
    <div className="flex flex-col gap-1.5">
      <span
        id={labelId}
        className={`px-1 text-caption ${invalid ? 'text-negative' : 'text-ink-muted'}`}
      >
        {label}
      </span>
      <div
        role="radiogroup"
        aria-labelledby={labelId}
        aria-invalid={invalid || undefined}
        aria-describedby={errorId}
        className={`grid h-9 auto-cols-fr grid-flow-col gap-0.5 rounded-[9px] bg-[#E3E3E8] p-0.5 dark:bg-surface-2 ${invalid ? 'ring-1 ring-negative' : ''}`}
      >
        {options.map((option, index) => {
          const selected = index === selectedIndex
          // Roving tabindex: only the selected option (or the first, if none) is a Tab stop.
          const tabbable = selected || (selectedIndex === -1 && index === 0)
          return (
            <button
              key={String(option.value)}
              ref={(element) => {
                buttons.current[index] = element
                if (tabbable && ref) {
                  if (typeof ref === 'function') ref(element)
                  else ref.current = element
                }
              }}
              type="button"
              role="radio"
              aria-checked={selected}
              tabIndex={tabbable ? 0 : -1}
              disabled={disabled}
              onClick={() => onChange(option.value)}
              onKeyDown={(event) => onKeyDown(event, index)}
              className={`truncate rounded-[7px] px-2 text-body active:opacity-70 disabled:opacity-40 ${
                selected
                  ? 'bg-surface font-semibold shadow-[0_1px_3px_rgb(0_0_0/0.12)] dark:bg-[#636366]'
                  : ''
              }`}
            >
              {option.label}
            </button>
          )
        })}
      </div>
    </div>
  )
}
