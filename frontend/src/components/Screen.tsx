import { Link, type LinkProps } from '@tanstack/react-router'
import { ChevronLeft } from 'lucide-react'
import { useEffect, type ReactNode } from 'react'

import { es } from '../i18n/es'

interface ScreenProps {
  title: string
  caption?: string
  /** Pushed screens (UI_DESIGN §3): an iOS back button with the previous screen's title. */
  back?: { to: LinkProps['to']; label: string }
  children?: ReactNode
}

/** A screen with the iOS large title (UI_DESIGN §4) that also sets the document title (§8). */
export const Screen = ({ title, caption, back, children }: ScreenProps) => {
  useEffect(() => {
    document.title = es.documentTitle(title)
  }, [title])

  return (
    <div className={`flex flex-col gap-4 px-4 pb-6 ${back ? '' : 'pt-3'}`}>
      {back ? (
        <div className="-mb-3 -ml-2 flex h-11 items-center">
          <Link
            to={back.to}
            className="flex min-h-11 items-center gap-0.5 pr-2 text-body-lg text-accent active:opacity-70"
          >
            <ChevronLeft size={22} strokeWidth={2.2} aria-hidden="true" className="shrink-0" />
            {back.label}
          </Link>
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
