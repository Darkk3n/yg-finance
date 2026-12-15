import { useEffect, type ReactNode } from 'react'

import { es } from '../i18n/es'

interface AuthLayoutProps {
  /** Document title (§8): "<title> · Finanzas YG". */
  title: string
  children: ReactNode
  /** The primary button and links, pinned to the bottom on the phone (thumb reach). */
  actions?: ReactNode
}

/**
 * Full-screen access flows without the tab bar (UI_DESIGN §4.14). Phone: content on `canvas`
 * with the actions at the bottom. `tablet` and up: the same content in a centered 400 px card.
 */
export const AuthLayout = ({ title, children, actions }: AuthLayoutProps) => {
  useEffect(() => {
    document.title = es.documentTitle(title)
  }, [title])

  return (
    <main className="flex min-h-dvh flex-col bg-canvas tablet:items-center tablet:justify-center tablet:p-6">
      <div className="flex flex-1 flex-col gap-6 px-6 pt-[calc(72px+env(safe-area-inset-top))] pb-[calc(48px+env(safe-area-inset-bottom))] tablet:min-h-[520px] tablet:w-[400px] tablet:flex-none tablet:rounded-sheet tablet:bg-surface tablet:px-8 tablet:pt-10 tablet:pb-8">
        {children}
        {actions ? <div className="mt-auto flex flex-col gap-2">{actions}</div> : null}
      </div>
    </main>
  )
}

/** App icon, name and tagline at the top of the login screen. */
export const AppHeader = ({ heading, subtitle }: { heading: string; subtitle: string }) => {
  return (
    <div className="flex flex-col items-center gap-3 text-center">
      <img src="/favicon.svg" alt="" width={72} height={72} className="size-18" />
      <h1 className="text-title-lg">{heading}</h1>
      <p className="text-body text-ink-muted">{subtitle}</p>
    </div>
  )
}
