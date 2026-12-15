import { Check, Share, SquarePlus, type LucideIcon } from 'lucide-react'

import { es } from '../i18n/es'
import { AuthLayout } from './AuthLayout'

const stepIcons: LucideIcon[] = [Share, SquarePlus, Check]

/**
 * "Agrégala a tu pantalla de inicio" (UI_DESIGN §4.14): only in iPhone/iPad Safari, once,
 * after registering or recovering access (see `shouldOfferInstall`).
 */
export const InstallScreen = ({ onContinue }: { onContinue: () => void }) => {
  return (
    <AuthLayout
      title={es.install.title}
      actions={
        <button
          type="button"
          onClick={onContinue}
          className="flex min-h-11 items-center self-center text-body-lg text-accent"
        >
          {es.install.notNow}
        </button>
      }
    >
      <header className="flex flex-col gap-1.5">
        <h1 className="text-title-lg">{es.install.title}</h1>
        <p className="text-body text-ink-muted">{es.install.caption}</p>
      </header>
      <ol className="overflow-hidden rounded-card bg-surface tablet:bg-surface-2">
        {es.install.steps.map(([before, strong, after], index) => {
          const Icon = stepIcons[index] ?? Check
          return (
            <li key={strong} className="pl-3.5 *:border-line not-first:*:border-t-[0.5px]">
              <div className="flex min-h-14 items-center gap-3 py-2 pr-3.5">
                <span
                  aria-hidden="true"
                  className="flex size-7 shrink-0 items-center justify-center rounded-full bg-accent/12 text-body font-semibold text-accent"
                >
                  {index + 1}
                </span>
                <span className="flex-1 text-body">
                  {before}
                  <strong className="font-semibold">{strong}</strong>
                  {after}
                </span>
                <Icon
                  size={20}
                  strokeWidth={1.8}
                  aria-hidden="true"
                  className="shrink-0 text-accent"
                />
              </div>
            </li>
          )
        })}
      </ol>
    </AuthLayout>
  )
}
