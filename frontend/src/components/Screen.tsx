import { Link, type LinkProps } from '@tanstack/react-router'
import { ChevronLeft } from 'lucide-react'
import { useEffect, type ReactNode } from 'react'

import { es } from '../i18n/es'

interface ScreenProps {
  title: string
  caption?: string
  /** Pushed screens (UI_DESIGN §3): an iOS back button with the previous screen's title. */
  back?: { to: LinkProps['to']; label: string }
  /** Header buttons on the right of the back row ("＋", "Editar"), 44×44 each (§5). */
  actions?: ReactNode
  children?: ReactNode
}

/** A screen with the iOS large title (UI_DESIGN §4) that also sets the document title (§8). */
export const Screen = ({ title, caption, back, actions, children }: ScreenProps) => {
  useEffect(() => {
    document.title = es.documentTitle(title)
  }, [title])

  return (
    <div className={`flex flex-col gap-4 px-4 pb-6 ${back || actions ? '' : 'pt-3'}`}>
      {back || actions ? (
        <div className="-mx-2 -mb-3 flex h-11 items-center justify-between">
          {back ? (
            <Link
              to={back.to}
              className="flex min-h-11 items-center gap-0.5 pr-2 text-body-lg text-accent active:opacity-70"
            >
              <ChevronLeft size={22} strokeWidth={2.2} aria-hidden="true" className="shrink-0" />
              {back.label}
            </Link>
          ) : (
            <span />
          )}
          {actions ? <div className="flex items-center">{actions}</div> : null}
        </div>
      ) : null}
      <header className="flex flex-col gap-0.5">
        {caption ? <p className="text-caption text-ink-muted">{caption}</p> : null}
        <h1 className="text-title-lg">{title}</h1>
      </header>
      {children}
    </div>
  )
}
