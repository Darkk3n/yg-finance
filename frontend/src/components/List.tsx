import { Link, type LinkProps } from '@tanstack/react-router'
import { ChevronRight, type LucideIcon } from 'lucide-react'
import { useState, type ReactNode } from 'react'

import { es } from '../i18n/es'

/** iOS grouped list (UI_DESIGN §5): a muted section title, a card of rows, an optional footer. */
export const ListSection = ({
  title,
  footer,
  children,
}: {
  title?: string
  footer?: string
  children: ReactNode
}) => {
  return (
    <section className="flex flex-col gap-1.5">
      {title ? <h2 className="px-4 text-table font-semibold text-ink-muted">{title}</h2> : null}
      <div className="overflow-hidden rounded-card bg-surface tablet:bg-surface-2">{children}</div>
      {footer ? <p className="px-4 text-caption text-ink-muted">{footer}</p> : null}
    </section>
  )
}

/** A group closed until tapped: "Terminados (3)", "Archivadas (2)" (UI_DESIGN §5). */
export const CollapsedGroup = ({ title, children }: { title: string; children: ReactNode }) => {
  const [expanded, setExpanded] = useState(false)
  return (
    <ListSection>
      <button
        type="button"
        aria-expanded={expanded}
        onClick={() => setExpanded(!expanded)}
        className="flex min-h-11 w-full items-center justify-between px-4 text-body text-ink active:bg-surface-2"
      >
        {title}
        <ChevronRight
          size={16}
          strokeWidth={1.8}
          aria-hidden="true"
          className={`text-ink-muted transition-transform duration-200 motion-reduce:transition-none ${expanded ? 'rotate-90' : ''}`}
        />
      </button>
      {expanded ? children : null}
    </ListSection>
  )
}

interface ListRowProps {
  /** A 20 px outline icon in `accent` before the title (Más rows, §4.11). */
  icon?: LucideIcon
  title: string
  /** A pill after the title ("Este dispositivo", "Tú"). */
  tag?: string
  subtitle?: string
  /** Right-aligned text before the chevron ("8 de 10 disponibles"). */
  value?: ReactNode
  /** Makes the row a button (opens a dialog). */
  onClick?: () => void
  /** Makes the row a link to a pushed screen. */
  to?: LinkProps['to']
}

/** A row: title (+ tag) over an optional subtitle; a chevron when it opens something. */
export const ListRow = ({ icon: Icon, title, tag, subtitle, value, onClick, to }: ListRowProps) => {
  const interactive = onClick !== undefined || to !== undefined
  const content = (
    <>
      {Icon ? (
        <Icon
          size={20}
          strokeWidth={1.8}
          aria-hidden="true"
          className="mr-3 shrink-0 self-center text-accent"
        />
      ) : null}
      {/* Separators are inset (§5): the border sits on the inner box, not the row. */}
      <span className="flex min-h-11 min-w-0 flex-1 items-center gap-2 py-1.5 pr-3.5">
        <span className="flex min-w-0 flex-1 flex-col gap-px text-left">
          <span className="flex min-w-0 items-center gap-1.5">
            <span className="truncate text-body">{title}</span>
            {tag ? <Tag>{tag}</Tag> : null}
          </span>
          {subtitle ? (
            <span className="truncate text-caption text-ink-muted">{subtitle}</span>
          ) : null}
        </span>
        {value !== undefined ? (
          <span className="shrink-0 text-body text-ink-muted">{value}</span>
        ) : null}
        {interactive ? (
          <ChevronRight
            size={16}
            strokeWidth={1.8}
            aria-hidden="true"
            className="shrink-0 text-ink-muted"
          />
        ) : null}
      </span>
    </>
  )
  const rowClass =
    'flex w-full items-stretch pl-4 text-ink [&:not(:first-child)>span]:border-t-[0.5px] [&>span]:border-line'

  if (to !== undefined) {
    return (
      <Link to={to} className={`${rowClass} active:bg-surface-2`}>
        {content}
      </Link>
    )
  }
  if (onClick) {
    return (
      <button type="button" onClick={onClick} className={`${rowClass} active:bg-surface-2`}>
        {content}
      </button>
    )
  }
  return <div className={rowClass}>{content}</div>
}

/** An accent-colored row action ("Agregar llave de acceso…"): text only, no chevron. */
export const ListAction = ({
  children,
  onClick,
  disabled,
  busy,
}: {
  children: ReactNode
  onClick: () => void
  disabled?: boolean
  busy?: boolean
}) => {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      className="flex min-h-11 w-full items-center gap-2 px-4 text-left text-body text-accent not-first:border-t-[0.5px] not-first:border-line active:bg-surface-2 disabled:opacity-40"
    >
      {children}
    </button>
  )
}

export const Tag = ({ children }: { children: ReactNode }) => {
  return (
    <span className="shrink-0 rounded-full bg-accent/12 px-1.5 text-[calc(11rem/17)] leading-[calc(16rem/17)] font-semibold text-accent">
      {children}
    </span>
  )
}

/** Loading placeholder rows with the same height as real ones (§4: skeletons, no spinner). */
export const SkeletonRows = ({ count }: { count: number }) => {
  return (
    <div aria-hidden="true">
      {Array.from({ length: count }, (_, index) => (
        <div key={index} className="flex min-h-11 items-center pl-4">
          <div className="flex h-full flex-1 flex-col gap-1.5 py-2.5 pr-3.5">
            <div className="h-3 w-2/5 animate-pulse rounded bg-surface-2 motion-reduce:animate-none tablet:bg-canvas" />
          </div>
        </div>
      ))}
    </div>
  )
}

/** A failed section (§4): "No se pudo cargar" + "Reintentar"; the rest of the screen still works. */
export const SectionError = ({ onRetry }: { onRetry: () => void }) => {
  return (
    <div className="flex min-h-11 items-center justify-between gap-2 px-4">
      <span className="text-body text-ink-muted">{es.common.loadError}</span>
      <button
        type="button"
        onClick={onRetry}
        className="min-h-11 text-body text-accent active:opacity-70"
      >
        {es.common.retry}
      </button>
    </div>
  )
}
