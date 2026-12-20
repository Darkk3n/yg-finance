import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { createFileRoute } from '@tanstack/react-router'
import { Plus } from 'lucide-react'
import { useState } from 'react'

import {
  categoriesQuery,
  createCategory,
  deleteCategory,
  renameCategory,
  reorderCategories,
  type Category,
} from '../../api/categories'
import { ApiError } from '../../api/client'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { ListRow, ListSection, SectionError, SkeletonRows } from '../../components/List'
import { NoticeDialog } from '../../components/NoticeDialog'
import { ReorderList, type ReorderItem } from '../../components/ReorderList'
import { Screen } from '../../components/Screen'
import { Spinner } from '../../components/Spinner'
import { TextFieldDialog } from '../../components/TextFieldDialog'
import { es } from '../../i18n/es'
import { errorMessage } from '../../lib/errors'
import { notify } from '../../lib/notify'

const t = es.categories
const NAME_MAX = 40 // categories.name limit (API and UI_DESIGN §6)

type NameDialog = { mode: 'new' } | { mode: 'rename'; category: Category }

const headerButton = 'flex min-h-11 items-center px-2 text-body-lg text-accent active:opacity-70'

// Categorías (UI_DESIGN §4.12), pushed from Más. Add and rename in a one-field dialog; "Editar"
// switches to delete (⊖) and drag-to-reorder, saved with "Listo".
const CategoriesScreen = () => {
  const queryClient = useQueryClient()
  const categories = useQuery(categoriesQuery)
  const [dialog, setDialog] = useState<NameDialog | null>(null)
  // The order being edited (ids), or null when not in Editar mode.
  const [order, setOrder] = useState<string[] | null>(null)
  const [deleting, setDeleting] = useState<Category | null>(null)
  const [blocked, setBlocked] = useState<string | null>(null)

  const refresh = () => queryClient.invalidateQueries({ queryKey: categoriesQuery.queryKey })
  const byId = new Map(categories.data?.map((category) => [category.id, category]))

  const saveName = useMutation({
    mutationFn: (name: string) =>
      dialog?.mode === 'rename' ? renameCategory(dialog.category.id, name) : createCategory(name),
    onSuccess: async () => {
      await refresh()
      notify.success(dialog?.mode === 'rename' ? t.renamed : t.added)
      setDialog(null)
    },
    onError: (error) => {
      // A taken name is shown under the field (below); everything else is a toast.
      if (!(error instanceof ApiError && error.code === 'category_name_taken')) {
        notify.error(errorMessage(error))
      }
    },
  })
  const nameTaken =
    saveName.error instanceof ApiError && saveName.error.code === 'category_name_taken'

  const saveOrder = useMutation({
    mutationFn: reorderCategories,
    onSuccess: (items) => {
      queryClient.setQueryData(categoriesQuery.queryKey, items)
      notify.success(t.orderSaved)
      setOrder(null)
    },
    onError: async (error) => {
      if (error instanceof ApiError && error.code === 'category_order_outdated') {
        // The other person added or deleted one meanwhile: reload, then they can try again.
        await refresh()
        setOrder(null)
        notify.error(t.orderOutdated)
      } else notify.error(errorMessage(error))
    },
  })

  const remove = useMutation({
    mutationFn: (category: Category) => deleteCategory(category.id),
    onSuccess: async (_, category) => {
      setOrder((current) => current?.filter((id) => id !== category.id) ?? null)
      setDeleting(null)
      await refresh()
      notify.success(t.deleted)
    },
    onError: (error, category) => {
      setDeleting(null)
      if (error instanceof ApiError && error.code === 'category_in_use') {
        const funds = error.body?.details?.funds
        const fund = Array.isArray(funds) && typeof funds[0] === 'string' ? funds[0] : null
        setBlocked(fund ? t.inUseFund(category.name, fund) : t.inUseBudget(category.name))
      } else notify.error(errorMessage(error))
    },
  })

  function openName(next: NameDialog) {
    saveName.reset()
    setDialog(next)
  }

  function finishEditing() {
    if (!order || !categories.data) return
    const unchanged = order.join() === categories.data.map((category) => category.id).join()
    if (unchanged) setOrder(null)
    else saveOrder.mutate(order)
  }

  function move(from: number, to: number) {
    setOrder((current) => {
      if (!current) return current
      const next = [...current]
      const [moved] = next.splice(from, 1)
      if (moved !== undefined) next.splice(to, 0, moved)
      return next
    })
  }

  const editing = order !== null
  const subtitle = (category: Category) =>
    category.covered_by ? t.coveredBy(category.covered_by) : undefined

  const actions = editing ? (
    <button
      type="button"
      onClick={finishEditing}
      disabled={saveOrder.isPending}
      className={`${headerButton} gap-2 font-semibold`}
    >
      {saveOrder.isPending ? <Spinner /> : null}
      {t.done}
    </button>
  ) : (
    <>
      <button
        type="button"
        onClick={() => categories.data && setOrder(categories.data.map((c) => c.id))}
        disabled={!categories.data?.length}
        className={`${headerButton} disabled:opacity-40`}
      >
        {t.edit}
      </button>
      <button
        type="button"
        aria-label={t.add}
        onClick={() => openName({ mode: 'new' })}
        className="flex size-11 items-center justify-center text-accent active:opacity-70"
      >
        <Plus size={24} strokeWidth={2} aria-hidden="true" />
      </button>
    </>
  )

  return (
    <Screen title={t.title} back={{ to: '/more', label: es.nav.more }} actions={actions}>
      {categories.data?.length ? (
        <p className="-mt-2 text-table text-ink-muted">{editing ? t.editCaption : t.caption}</p>
      ) : null}

      {categories.isPending ? (
        <ListSection>
          <SkeletonRows count={6} />
        </ListSection>
      ) : null}
      {categories.isError ? (
        <ListSection>
          <SectionError onRetry={() => void categories.refetch()} />
        </ListSection>
      ) : null}

      {categories.data && categories.data.length === 0 ? (
        <div className="flex flex-col items-center gap-3 py-12 text-center">
          <p className="text-title">{t.empty}</p>
          <button
            type="button"
            onClick={() => openName({ mode: 'new' })}
            className="flex h-[50px] items-center rounded-control bg-accent px-6 text-title text-on-accent active:opacity-70"
          >
            {t.add}
          </button>
        </div>
      ) : null}

      {categories.data?.length && !editing ? (
        <ListSection>
          {categories.data.map((category) => (
            <ListRow
              key={category.id}
              title={category.name}
              subtitle={subtitle(category)}
              onClick={() => openName({ mode: 'rename', category })}
            />
          ))}
        </ListSection>
      ) : null}

      {editing ? (
        <ReorderList
          items={order.flatMap((id): ReorderItem[] => {
            const category = byId.get(id)
            return category ? [{ id, title: category.name, subtitle: subtitle(category) }] : [] // deleted on another device meanwhile
          })}
          onMove={move}
          onDelete={(item) => {
            const category = byId.get(item.id)
            if (category) setDeleting(category)
          }}
          deleteLabel={t.deleteLabel}
          moveLabel={t.move}
          moveHint={t.moveHint}
        />
      ) : null}

      <TextFieldDialog
        open={dialog !== null}
        onOpenChange={(open) => !open && setDialog(null)}
        title={dialog?.mode === 'rename' ? t.renameTitle : t.newTitle}
        label={t.name}
        initialValue={dialog?.mode === 'rename' ? dialog.category.name : ''}
        maxLength={NAME_MAX}
        requiredMessage={es.validation.nameRequired}
        busy={saveName.isPending}
        onSave={(name) => saveName.mutate(name)}
        error={nameTaken ? t.nameTaken : undefined}
        onEdit={() => nameTaken && saveName.reset()}
      />
      <ConfirmDialog
        open={deleting !== null}
        onOpenChange={(open) => !open && setDeleting(null)}
        title={deleting ? t.deleteConfirm(deleting.name) : ''}
        message={t.deleteMessage}
        confirmLabel={es.common.delete}
        destructive
        busy={remove.isPending}
        busyLabel={t.deleting}
        onConfirm={() => deleting && remove.mutate(deleting)}
      />
      <NoticeDialog
        open={blocked !== null}
        onOpenChange={(open) => !open && setBlocked(null)}
        title={t.inUseTitle}
        message={blocked ?? ''}
      />
    </Screen>
  )
}

export const Route = createFileRoute('/_app/categories')({
  component: CategoriesScreen,
})
