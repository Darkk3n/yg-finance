import { Menu } from 'lucide-react'
import { useId, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react'

import { useCardBackground } from './Sheet'

export interface ReorderItem {
  id: string
  title: string
  subtitle?: string
}

interface ReorderListProps {
  items: ReorderItem[]
  /** Move the item at `from` to `to` (the parent owns the order). */
  onMove: (from: number, to: number) => void
  /** The red ⊖ button on the left of each row. */
  onDelete: (item: ReorderItem) => void
  deleteLabel: (title: string) => string
  moveLabel: (title: string) => string
  /** Screen-reader hint for the handles ("Usa las flechas…"). */
  moveHint: string
}

/**
 * iOS edit-mode list (UI_DESIGN §4.12): a red ⊖ on the left, a drag handle on the right.
 * Dragging the handle moves the row; with a keyboard, the handle moves it with ↑ / ↓ (§8: every
 * gesture has an alternative). Our own pointer-event code, no drag-and-drop library (§10).
 */
export const ReorderList = ({
  items,
  onMove,
  onDelete,
  deleteLabel,
  moveLabel,
  moveHint,
}: ReorderListProps) => {
  const background = useCardBackground()
  const hintId = useId()
  // The row being dragged and how far the pointer is from where that row now sits.
  const [drag, setDrag] = useState<{ id: string; offset: number } | null>(null)
  const dragState = useRef<{ index: number; anchorY: number; rowHeight: number } | null>(null)

  function onPointerDown(event: PointerEvent<HTMLButtonElement>, index: number, id: string) {
    const row = event.currentTarget.closest('li')
    if (!row) return
    // Capture: the handle keeps getting move events even when the finger leaves it.
    event.currentTarget.setPointerCapture(event.pointerId)
    dragState.current = { index, anchorY: event.clientY, rowHeight: row.offsetHeight }
    setDrag({ id, offset: 0 })
  }

  function onPointerMove(event: PointerEvent<HTMLButtonElement>) {
    const state = dragState.current
    if (!state || !drag) return
    let offset = event.clientY - state.anchorY
    // Past half a row, swap with the neighbour and re-anchor, so the row follows the finger.
    while (offset > state.rowHeight / 2 && state.index < items.length - 1) {
      onMove(state.index, state.index + 1)
      state.index += 1
      state.anchorY += state.rowHeight
      offset -= state.rowHeight
    }
    while (offset < -state.rowHeight / 2 && state.index > 0) {
      onMove(state.index, state.index - 1)
      state.index -= 1
      state.anchorY -= state.rowHeight
      offset += state.rowHeight
    }
    setDrag({ id: drag.id, offset })
  }

  function endDrag() {
    dragState.current = null
    setDrag(null)
  }

  function onKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    const to = event.key === 'ArrowUp' ? index - 1 : event.key === 'ArrowDown' ? index + 1 : null
    if (to === null) return
    event.preventDefault()
    if (to >= 0 && to < items.length) onMove(index, to)
  }

  return (
    <>
      <p id={hintId} className="sr-only">
        {moveHint}
      </p>
      <ul className={`overflow-hidden rounded-card ${background}`}>
        {items.map((item, index) => {
          const dragging = drag?.id === item.id
          return (
            <li
              key={item.id}
              style={dragging ? { transform: `translateY(${drag.offset}px)` } : undefined}
              className={`relative flex items-stretch pl-3 ${background} ${dragging ? 'z-10 shadow-float' : ''}`}
            >
              <button
                type="button"
                aria-label={deleteLabel(item.title)}
                onClick={() => onDelete(item)}
                className="flex w-8 shrink-0 items-center active:opacity-70"
              >
                {/* iOS delete control: a red disc with a white bar. */}
                <span
                  aria-hidden="true"
                  className="flex size-[22px] items-center justify-center rounded-full bg-negative"
                >
                  <span className="h-0.5 w-2.5 rounded-full bg-white" />
                </span>
              </button>
              <span
                className={`flex min-h-11 min-w-0 flex-1 items-center gap-2 py-1.5 ${index > 0 && !dragging ? 'border-t-[0.5px] border-line' : ''}`}
              >
                <span className="flex min-w-0 flex-1 flex-col gap-px">
                  <span className="truncate text-body">{item.title}</span>
                  {item.subtitle ? (
                    <span className="truncate text-caption text-ink-muted">{item.subtitle}</span>
                  ) : null}
                </span>
                <button
                  type="button"
                  aria-label={moveLabel(item.title)}
                  aria-describedby={hintId}
                  onPointerDown={(event) => onPointerDown(event, index, item.id)}
                  onPointerMove={onPointerMove}
                  onPointerUp={endDrag}
                  onPointerCancel={endDrag}
                  onKeyDown={(event) => onKeyDown(event, index)}
                  // touch-none: a drag on the handle moves the row instead of scrolling the page.
                  className="flex size-11 shrink-0 cursor-grab touch-none items-center justify-center text-ink-muted active:cursor-grabbing"
                >
                  <Menu size={20} strokeWidth={1.8} aria-hidden="true" />
                </button>
              </span>
            </li>
          )
        })}
      </ul>
    </>
  )
}
