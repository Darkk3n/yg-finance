import type { ButtonHTMLAttributes, ReactNode } from 'react'

import { Spinner } from './Spinner'

interface PrimaryButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  /** While true: spinner + `busyLabel`, and the button is disabled (UI_DESIGN §5 "saving"). */
  busy?: boolean
  busyLabel?: string
  icon?: ReactNode
}

/** Full-width primary button (UI_DESIGN §5): one per screen or sheet, at the bottom. */
export const PrimaryButton = ({
  busy = false,
  busyLabel,
  icon,
  children,
  disabled,
  className = '',
  type = 'button',
  ...rest
}: PrimaryButtonProps) => {
  return (
    <button
      type={type}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      className={`flex h-[50px] w-full items-center justify-center gap-2 rounded-control bg-accent text-title text-on-accent active:opacity-70 disabled:opacity-40 ${busy ? 'disabled:opacity-100' : ''} ${className}`}
      {...rest}
    >
      {busy ? <Spinner /> : icon}
      {busy && busyLabel ? busyLabel : children}
    </button>
  )
}
