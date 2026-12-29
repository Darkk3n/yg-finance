import { useQuery } from '@tanstack/react-query'
import { Check } from 'lucide-react'
import { useState, type ReactNode, type Ref } from 'react'

import { categoriesQuery } from '../api/categories'
import { es } from '../i18n/es'
import { SectionError, SkeletonRows } from './List'
import { PickerRow } from './PickerRow'
import { useCardBackground } from './Sheet'

interface CategoryRowProps {
  /** Defaults to "Categoría" (a fund's row is "Cubre"). */
  label?: string
  value: string | null
  onChange: (categoryId: string | null) => void
  /** The saved name, for an item whose category was deleted and is no longer in the list. */
  savedName?: string | null
  /** No "Sin categoría" option; empty shows "Elegir". */
  required?: boolean
  errorId?: string | undefined
  disabled?: boolean
  ref?: Ref<HTMLButtonElement>
}

/** A picker row for a category (UI_DESIGN §5): the household's list, a check on the chosen one. */
export const CategoryRow = ({
  label = es.fields.category,
  value,
  onChange,
  savedName,
  required = false,
  ...row
}: CategoryRowProps) => {
  const [open, setOpen] = useState(false)
  const categories = useQuery(categoriesQuery)
  const none = required ? es.common.choose : es.fields.noCategory
  const name =
    value === null
      ? none
      : (categories.data?.find((category) => category.id === value)?.name ?? savedName ?? '')

  function pick(id: string | null) {
    onChange(id)
    setOpen(false)
  }

  return (
    <PickerRow label={label} value={name} open={open} onOpenChange={setOpen} {...row}>
      <CategoryList label={label}>
        {categories.isPending ? <SkeletonRows count={5} /> : null}
        {categories.isError ? <SectionError onRetry={() => void categories.refetch()} /> : null}
        {categories.data && !required ? (
          <Option label={none} selected={value === null} onPick={() => pick(null)} />
        ) : null}
        {categories.data?.map((category) => (
          <Option
            key={category.id}
            label={category.name}
            selected={category.id === value}
            onPick={() => pick(category.id)}
          />
        ))}
      </CategoryList>
    </PickerRow>
  )
}

const CategoryList = ({ label, children }: { label: string; children: ReactNode }) => {
  const background = useCardBackground() // read inside the picker's sheet
  return (
    <div
      role="radiogroup"
      aria-label={label}
      className={`shrink-0 overflow-hidden rounded-card ${background}`}
    >
      {children}
    </div>
  )
}

const Option = ({
  label,
  selected,
  onPick,
}: {
  label: string
  selected: boolean
  onPick: () => void
}) => (
  <div className="pl-3.5 *:border-line not-first:*:border-t-[0.5px]">
    <button
      type="button"
      role="radio"
      aria-checked={selected}
      onClick={onPick}
      className="flex min-h-11 w-full items-center gap-2 pr-3.5 text-left active:opacity-70"
    >
      <span className="min-w-0 flex-1 truncate text-body-lg">{label}</span>
      {selected ? (
        <Check size={20} strokeWidth={1.8} aria-hidden="true" className="shrink-0 text-accent" />
      ) : null}
    </button>
  </div>
)
