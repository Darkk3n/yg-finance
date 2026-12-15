import { useEffect, type ReactNode } from 'react'

import { es } from '../i18n/es'

interface ScreenProps {
  title: string
  caption?: string
  children?: ReactNode
}

/** A screen with the iOS large title (UI_DESIGN §4) that also sets the document title (§8). */
export const Screen = ({ title, caption, children }: ScreenProps) => {
  useEffect(() => {
    document.title = es.documentTitle(title)
  }, [title])

  return (
    <div className="flex flex-col gap-4 px-4 pt-3 pb-6">
      <header className="flex flex-col gap-0.5">
        {caption ? <p className="text-caption text-ink-muted">{caption}</p> : null}
        <h1 className="text-title-lg">{title}</h1>
      </header>
      {children}
    </div>
  )
}
