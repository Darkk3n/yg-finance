import * as Dialog from '@radix-ui/react-dialog'
import { createContext, useContext, type ReactNode } from 'react'

import { es } from '../i18n/es'

/** True inside a sheet: grouped cards there use `surface` / dark `surface-2` (UI_DESIGN §5). */
const InSheetContext = createContext(false)

export function useInSheet(): boolean {
  return useContext(InSheetContext)
}

/** The background of a grouped card: on the screen, or inside a sheet. */
export function useCardBackground(): string {
  return useInSheet() ? 'bg-surface dark:bg-surface-2' : 'bg-surface tablet:bg-surface-2'
}

interface SheetProps {
  title: string
  /** The user asked to close it: Cancelar, Escape, or the backdrop on `tablet` / `lg`. */
  onClose: () => void
  children: ReactNode
  /**
   * `form` (default): almost full height on the phone, ~540 px modal from `tablet`.
   * `compact`: as tall as its content (pickers), a 360 px modal from `tablet`.
   */
  size?: 'form' | 'compact'
}

const wide = () => window.matchMedia('(min-width: 600px)').matches

/**
 * A create/edit form or a picker (UI_DESIGN §5 "Sheet"): a bottom sheet with a grabber on the
 * phone, a centered modal from `tablet`. Header: Cancelar on the left, the title centered,
 * nothing on the right (the save button is at the bottom of the content).
 *
 * It is always open while mounted: screens render it from a route (closing navigates away, so
 * the browser back closes it too) or from state. Radix traps focus, sets `aria-modal`, handles
 * Escape and returns focus to the opener (§8). Not built yet: drag down to dismiss (§7) and the
 * closing slide.
 */
export const Sheet = ({ title, onClose, children, size = 'form' }: SheetProps) => {
  const layout =
    size === 'form'
      ? 'top-11 tablet:top-1/2 tablet:max-h-[min(90dvh,860px)] tablet:w-[540px]'
      : 'max-h-[85dvh] tablet:top-1/2 tablet:w-[360px]'

  return (
    <Dialog.Root open onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 animate-fade-in bg-black/40" />
        <Dialog.Content
          aria-describedby={undefined}
          // The phone's backdrop is only the strip above the sheet: tapping it does nothing (§5).
          onPointerDownOutside={(event) => !wide() && event.preventDefault()}
          className={`fixed inset-x-0 bottom-0 flex animate-sheet-up flex-col overflow-hidden rounded-t-sheet bg-canvas text-ink outline-none motion-reduce:animate-fade-in tablet:inset-x-auto tablet:bottom-auto tablet:left-1/2 tablet:-translate-x-1/2 tablet:-translate-y-1/2 tablet:animate-modal-in tablet:rounded-card tablet:shadow-float dark:bg-surface ${layout}`}
        >
          <div aria-hidden="true" className="flex justify-center pt-1.5 tablet:hidden">
            <span className="h-[5px] w-9 rounded-full bg-line" />
          </div>
          <header className="grid shrink-0 grid-cols-[1fr_auto_1fr] items-center px-2 tablet:pt-1.5">
            <Dialog.Close className="min-h-11 justify-self-start px-2 text-body-lg text-accent active:opacity-70">
              {es.common.cancel}
            </Dialog.Close>
            <Dialog.Title className="truncate text-title">{title}</Dialog.Title>
            <span />
          </header>
          <div className="flex min-h-0 flex-1 flex-col overflow-y-auto overscroll-contain px-4 pt-2 pb-[calc(env(safe-area-inset-bottom)+20px)]">
            <InSheetContext value={true}>{children}</InSheetContext>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
