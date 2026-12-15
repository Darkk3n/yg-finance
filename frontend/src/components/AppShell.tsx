import { Link, Outlet } from '@tanstack/react-router'
import { Ellipsis, House, Plus, ReceiptText, Table2, type LucideIcon } from 'lucide-react'

import { es } from '../i18n/es'

interface NavItem {
  to: '/' | '/expenses' | '/forecast' | '/more'
  label: string
  icon: LucideIcon
}

const leftItems: NavItem[] = [
  { to: '/', label: es.nav.home, icon: House },
  { to: '/expenses', label: es.nav.expenses, icon: ReceiptText },
]
const rightItems: NavItem[] = [
  { to: '/forecast', label: es.nav.forecast, icon: Table2 },
  { to: '/more', label: es.nav.more, icon: Ellipsis },
]
const allItems = [...leftItems, ...rightItems]

const ICON_STROKE = 1.8 // UI_DESIGN §1

/**
 * Tab shell (UI_DESIGN §3): bottom tab bar below `lg`, left sidebar from `lg` up.
 * The ＋ (Nuevo gasto) opens the expense sheet once it exists (build step 5).
 */
export const AppShell = () => {
  return (
    <div className="min-h-dvh pt-[env(safe-area-inset-top)] lg:flex">
      <nav
        aria-label={es.nav.mainNavigation}
        className="sticky top-0 hidden h-dvh w-[220px] shrink-0 flex-col gap-1 border-r border-line bg-tabbar px-3 py-4 lg:flex"
      >
        <p className="px-3 pb-3 text-title">{es.appName}</p>
        <button
          type="button"
          disabled
          className="mb-3 flex h-11 items-center justify-center gap-2 rounded-control bg-accent text-title text-on-accent disabled:opacity-40"
        >
          <Plus size={20} strokeWidth={ICON_STROKE} aria-hidden="true" />
          {es.nav.newExpense}
        </button>
        {allItems.map((item) => (
          <Link
            key={item.to}
            to={item.to}
            className="flex h-11 items-center gap-3 rounded-control px-3 text-body text-ink"
            activeProps={{
              className: 'bg-surface-2 font-semibold text-accent',
              'aria-current': 'page',
            }}
            activeOptions={{ exact: item.to === '/' }}
          >
            <item.icon size={20} strokeWidth={ICON_STROKE} aria-hidden="true" />
            {item.label}
          </Link>
        ))}
      </nav>

      <main className="mx-auto w-full pb-[calc(56px+env(safe-area-inset-bottom))] tablet:max-w-[640px] lg:max-w-[720px] lg:pb-0">
        <Outlet />
      </main>

      <nav
        aria-label={es.nav.mainNavigation}
        className="fixed inset-x-0 bottom-0 grid grid-cols-5 border-t border-line bg-tabbar/90 pb-[env(safe-area-inset-bottom)] backdrop-blur-md lg:hidden"
      >
        {leftItems.map((item) => (
          <TabLink key={item.to} item={item} />
        ))}
        <div className="flex items-center justify-center">
          <button
            type="button"
            disabled
            aria-label={es.nav.newExpense}
            className="flex size-11 items-center justify-center rounded-full bg-accent text-on-accent disabled:opacity-40"
          >
            <Plus size={24} strokeWidth={2.2} aria-hidden="true" />
          </button>
        </div>
        {rightItems.map((item) => (
          <TabLink key={item.to} item={item} />
        ))}
      </nav>
    </div>
  )
}

const TabLink = ({ item }: { item: NavItem }) => {
  return (
    <Link
      to={item.to}
      className="flex h-14 flex-col items-center justify-center gap-0.5 text-tab text-ink-muted"
      activeProps={{ className: 'text-accent', 'aria-current': 'page' }}
      activeOptions={{ exact: item.to === '/' }}
    >
      <item.icon size={24} strokeWidth={ICON_STROKE} aria-hidden="true" />
      {item.label}
    </Link>
  )
}
