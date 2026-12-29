import { useId, type KeyboardEvent, type Ref } from 'react'

interface ChipsProps<T extends string> {
  /** Shown above the chips in `caption` size, and the group's accessible name. */
  label: string
  options: { value: T; label: string }[]
  value: T | undefined
  onChange: (value: T) => void
  errorId?: string | undefined
  disabled?: boolean
  /** Focused by React Hook Form when this is the first invalid field. */
  ref?: Ref<HTMLButtonElement>
}

/**
 * Single choice from a list that can grow (UI_DESIGN §5 "Chips"): scrolls sideways, without a
 * scrollbar. A radio group like `SegmentedControl`: arrows move the selection, one Tab stop.
 */
export const Chips = <T extends string>({
  label,
  options,
  value,
  onChange,
  errorId,
  disabled,
  ref,
}: ChipsProps<T>) => {
  const labelId = useId()
  const selectedIndex = options.findIndex((option) => option.value === value)
  const tabStop = Math.max(selectedIndex, 0)
  const invalid = errorId !== undefined

  function onKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key]
    if (step === undefined) return
    event.preventDefault()
    const next = (index + step + options.length) % options.length
    onChange(options[next]!.value)
    const chip = event.currentTarget.parentElement?.children[next]
    if (chip instanceof HTMLElement) chip.focus() // also scrolls it into view
  }

  return (
    <div className="flex flex-col gap-0.5">
      <span
        id={labelId}
        className={`px-1 text-caption ${invalid ? 'text-negative' : 'text-ink-muted'}`}
      >
        {label}
      </span>
      {/* Full-bleed: chips scroll under the sheet's 16 px side padding. */}
      <div
        role="radiogroup"
        aria-labelledby={labelId}
        aria-invalid={invalid || undefined}
        aria-describedby={errorId}
        className="-mx-4 flex [scrollbar-width:none] gap-2 overflow-x-auto px-4"
      >
        {options.map((option, index) => {
          const selected = index === selectedIndex
          return (
            // 44 px to touch, 36 px to look at.
            <button
              key={option.value}
              ref={index === tabStop ? ref : undefined}
              type="button"
              role="radio"
              aria-checked={selected}
              tabIndex={index === tabStop ? 0 : -1}
              disabled={disabled}
              onClick={() => onChange(option.value)}
              onKeyDown={(event) => onKeyDown(event, index)}
              className="group flex h-11 shrink-0 items-center outline-none active:opacity-70 disabled:opacity-40"
            >
              <span
                className={`flex h-9 items-center rounded-full border px-3.5 text-body whitespace-nowrap group-focus-visible:outline-2 group-focus-visible:-outline-offset-4 group-focus-visible:outline-accent ${
                  selected
                    ? 'border-accent bg-accent font-semibold text-on-accent group-focus-visible:outline-on-accent'
                    : 'border-line bg-surface dark:bg-surface-2'
                }`}
              >
                {option.label}
              </span>
            </button>
          )
        })}
      </div>
    </div>
  )
}
