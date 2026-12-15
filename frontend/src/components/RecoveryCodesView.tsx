import { useBlocker } from '@tanstack/react-router'
import { TriangleAlert } from 'lucide-react'
import { useId, useRef, useState } from 'react'

import { es } from '../i18n/es'
import { notify } from '../lib/notify'
import { PrimaryButton } from './Button'
import { ConfirmDialog } from './ConfirmDialog'

interface RecoveryCodesViewProps {
  codes: string[]
  onDone: () => void
}

const canShare = typeof navigator !== 'undefined' && typeof navigator.share === 'function'

/**
 * The new recovery codes (UI_DESIGN §4.13), shown once: after registering and after
 * "Generar códigos nuevos". Leaving any way other than Listo asks for confirmation.
 */
export const RecoveryCodesView = ({ codes, onDone }: RecoveryCodesViewProps) => {
  const [saved, setSaved] = useState(false)
  const savedId = useId()
  const allowLeave = useRef(false)

  // In-app navigation (back button, links) shows our dialog; closing or reloading the tab shows
  // the browser's own "Leave site?" prompt (it can't be customized).
  const blocker = useBlocker({
    shouldBlockFn: () => !allowLeave.current,
    enableBeforeUnload: () => !allowLeave.current,
    withResolver: true,
  })

  const text = codes.join('\n')

  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      notify.success(es.recoveryCodes.copied)
    } catch {
      notify.error(es.errors.generic)
    }
  }

  async function share() {
    try {
      await navigator.share({ title: es.recoveryCodes.shareTitle, text })
    } catch (error) {
      // Closing the share sheet rejects with AbortError: not a failure.
      if (!(error instanceof Error && error.name === 'AbortError')) notify.error(es.errors.generic)
    }
  }

  function finish() {
    allowLeave.current = true
    onDone()
  }

  const secondaryButton =
    'h-11 rounded-control bg-accent/12 text-body font-semibold text-accent active:opacity-70'

  return (
    <div className="flex flex-col gap-4">
      <header className="flex flex-col gap-0.5">
        <h1 className="text-title-lg">{es.recoveryCodes.title}</h1>
        <p className="text-table text-ink-muted">{es.recoveryCodes.caption}</p>
      </header>

      <div className="flex gap-2.5 rounded-card bg-warning/12 px-3.5 py-3">
        <TriangleAlert
          size={20}
          strokeWidth={1.8}
          aria-hidden="true"
          className="mt-px shrink-0 text-warning"
        />
        <p className="text-table">{es.recoveryCodes.warning}</p>
      </div>

      <ul className="grid grid-cols-2 justify-items-center gap-x-4 gap-y-2.5 rounded-card bg-surface p-4 tablet:bg-surface-2">
        {codes.map((code) => (
          <li key={code} className="font-mono text-body-lg tracking-wide tabular-nums">
            {code}
          </li>
        ))}
      </ul>

      <div className={`grid gap-3 ${canShare ? 'grid-cols-2' : 'grid-cols-1'}`}>
        <button type="button" onClick={() => void copy()} className={secondaryButton}>
          {es.recoveryCodes.copy}
        </button>
        {canShare ? (
          <button type="button" onClick={() => void share()} className={secondaryButton}>
            {es.recoveryCodes.share}
          </button>
        ) : null}
      </div>

      <div className="rounded-card bg-surface tablet:bg-surface-2">
        <label htmlFor={savedId} className="flex min-h-11 items-center gap-3 px-3.5 text-body">
          <input
            id={savedId}
            type="checkbox"
            checked={saved}
            onChange={(event) => setSaved(event.target.checked)}
            className="size-[22px] accent-accent"
          />
          {es.recoveryCodes.saved}
        </label>
      </div>

      <PrimaryButton disabled={!saved} onClick={finish}>
        {es.recoveryCodes.done}
      </PrimaryButton>

      <ConfirmDialog
        open={blocker.status === 'blocked'}
        onOpenChange={(open) => {
          if (!open) blocker.reset?.()
        }}
        title={es.recoveryCodes.leaveTitle}
        message={es.recoveryCodes.leaveMessage}
        confirmLabel={es.recoveryCodes.leave}
        cancelLabel={es.recoveryCodes.stay}
        destructive
        onConfirm={() => blocker.proceed?.()}
      />
    </div>
  )
}
