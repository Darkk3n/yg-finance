import { useBlocker } from '@tanstack/react-router'
import { useCallback, useEffect, useRef, type ReactNode, type RefObject } from 'react'

import { es } from '../i18n/es'
import { ConfirmDialog } from './ConfirmDialog'

interface FormSheet {
  /** For the `<form>`: ⌘/Ctrl + Enter submits it (UI_DESIGN §7). */
  formRef: RefObject<HTMLFormElement | null>
  /** Call before closing after a save or delete, so it doesn't ask. */
  allowLeave: () => void
  /** Render it inside the sheet: "¿Descartar los cambios?". */
  discardDialog: ReactNode
}

/**
 * What every form sheet that lives on a route does (UI_DESIGN §5, §7): leaving with edited fields
 * (Cancelar, Escape, the browser back, a link) asks first, and ⌘/Ctrl + Enter saves.
 * `isDirty` runs when navigating, not during render.
 */
export function useFormSheet({ isDirty }: { isDirty: () => boolean }): FormSheet {
  const leaving = useRef(false)
  const mustAsk = () => isDirty() && !leaving.current
  const blocker = useBlocker({
    shouldBlockFn: mustAsk,
    enableBeforeUnload: mustAsk,
    withResolver: true,
  })
  const allowLeave = useCallback(() => {
    leaving.current = true
  }, [])

  const formRef = useRef<HTMLFormElement>(null)
  useEffect(() => {
    function onKeyDown(event: globalThis.KeyboardEvent) {
      if (event.key !== 'Enter' || !(event.metaKey || event.ctrlKey)) return
      // Not while a picker or a dialog is open over the form.
      const sheet = formRef.current?.closest('[role="dialog"]')
      if (!(event.target instanceof Node) || !sheet?.contains(event.target)) return
      event.preventDefault()
      formRef.current?.requestSubmit()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  const discardDialog = (
    <ConfirmDialog
      open={blocker.status === 'blocked'}
      onOpenChange={(open) => !open && blocker.reset?.()}
      title={es.common.discardTitle}
      confirmLabel={es.common.discard}
      cancelLabel={es.common.keepEditing}
      destructive
      onConfirm={() => blocker.proceed?.()}
    />
  )
  return { formRef, allowLeave, discardDialog }
}
