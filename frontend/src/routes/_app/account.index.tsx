import { useMutation, useQuery, useQueryClient, useSuspenseQuery } from '@tanstack/react-query'
import { createFileRoute } from '@tanstack/react-router'
import { useState } from 'react'

import {
  addPasskey,
  deletePasskey,
  householdQuery,
  passkeysQuery,
  renamePasskey,
  updateDisplayName,
  type Passkey,
} from '../../api/account'
import { ApiError } from '../../api/client'
import { recoveryCodesCountQuery } from '../../api/recoveryCodes'
import { sessionQuery } from '../../api/session'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { ListAction, ListRow, ListSection, SectionError, SkeletonRows } from '../../components/List'
import { NoticeDialog } from '../../components/NoticeDialog'
import { Screen } from '../../components/Screen'
import { Spinner } from '../../components/Spinner'
import { TextFieldDialog } from '../../components/TextFieldDialog'
import { es } from '../../i18n/es'
import { errorMessage } from '../../lib/errors'
import { formatDaysAgo, formatFullDate, formatShortDate, householdDate } from '../../lib/format'
import { notify } from '../../lib/notify'
import { isPasskeyAlreadyOnDevice, isPasskeyCancelled } from '../../lib/passkeys'
import { FEW_RECOVERY_CODES_LEFT } from '../../lib/recoveryCode'

// The API's limits (backend/app/schemas/auth.py).
const DISPLAY_NAME_MAX = 30
const DEVICE_LABEL_MAX = 40

const t = es.account

const AccountScreen = () => {
  return (
    <Screen title={t.title} back={{ to: '/more', label: es.nav.more }}>
      <ProfileCard />
      <PasskeysSection />
      <RecoverySection />
      <HouseholdSection />
    </Screen>
  )
}

// ---- 1. Profile ---------------------------------------------------------------------------

const ProfileCard = () => {
  const queryClient = useQueryClient()
  const { data: user } = useSuspenseQuery(sessionQuery) // loaded by the _app layout
  const [editing, setEditing] = useState(false)

  const rename = useMutation({
    mutationFn: updateDisplayName,
    onSuccess: (updated) => {
      queryClient.setQueryData(sessionQuery.queryKey, updated)
      void queryClient.invalidateQueries({ queryKey: householdQuery.queryKey }) // member list
      setEditing(false)
      notify.success(t.nameSaved)
    },
    onError: (error) => notify.error(errorMessage(error)),
  })

  return (
    <div className="flex items-center gap-3.5 rounded-card bg-surface px-4 py-3.5 tablet:bg-surface-2">
      <span
        aria-hidden="true"
        className="flex size-12 shrink-0 items-center justify-center rounded-full bg-accent/12 text-[calc(20rem/17)] font-semibold text-accent"
      >
        {user.display_name.charAt(0).toUpperCase()}
      </span>
      <span className="flex min-w-0 flex-1 flex-col gap-px">
        <span className="truncate text-title">{user.display_name}</span>
        <span className="truncate text-table text-ink-muted">{user.email}</span>
      </span>
      <button
        type="button"
        onClick={() => setEditing(true)}
        className="min-h-11 shrink-0 text-body text-accent active:opacity-70"
      >
        {t.changeName}
      </button>

      <TextFieldDialog
        open={editing}
        onOpenChange={setEditing}
        title={t.changeName}
        label={t.name}
        initialValue={user.display_name}
        maxLength={DISPLAY_NAME_MAX}
        requiredMessage={es.validation.nameRequired}
        busy={rename.isPending}
        onSave={(name) => rename.mutate(name)}
      />
    </div>
  )
}

// ---- 2. Llaves de acceso ------------------------------------------------------------------

function passkeyName(passkey: Passkey): string {
  return passkey.device_label ?? t.passkeys.unnamed
}

function passkeySubtitle(passkey: Passkey): string {
  const added = t.passkeys.added(formatFullDate(householdDate(passkey.created_at)))
  if (!passkey.last_used_at) return added
  return `${added} · ${t.passkeys.used(formatDaysAgo(householdDate(passkey.last_used_at)))}`
}

const PasskeysSection = () => {
  const queryClient = useQueryClient()
  const passkeys = useQuery(passkeysQuery)
  const [editing, setEditing] = useState<Passkey | null>(null)
  const [deleting, setDeleting] = useState<Passkey | null>(null)
  const [lastOneBlocked, setLastOneBlocked] = useState(false)

  const refresh = () => queryClient.invalidateQueries({ queryKey: passkeysQuery.queryKey })

  const add = useMutation({
    mutationFn: addPasskey,
    onSuccess: async () => {
      await refresh()
      notify.success(t.passkeys.addedToast)
    },
    onError: (error) => {
      if (isPasskeyCancelled(error)) return
      if (isPasskeyAlreadyOnDevice(error)) notify.error(t.passkeys.alreadyOnDevice)
      else if (error instanceof ApiError && error.code === 'passkey_invalid') {
        notify.error(t.passkeys.addFailed)
      } else notify.error(errorMessage(error))
    },
  })

  const rename = useMutation({
    mutationFn: ({ id, label }: { id: string; label: string }) => renamePasskey(id, label),
    onSuccess: async () => {
      await refresh()
      setEditing(null)
      notify.success(t.passkeys.renamed)
    },
    onError: (error) => notify.error(errorMessage(error)),
  })

  const remove = useMutation({
    mutationFn: (passkey: Passkey) => deletePasskey(passkey.id),
    onSuccess: async () => {
      await refresh()
      setDeleting(null)
      notify.success(t.passkeys.deleted)
    },
    onError: (error) => {
      setDeleting(null)
      if (error instanceof ApiError && error.code === 'last_passkey') setLastOneBlocked(true)
      else notify.error(errorMessage(error))
    },
  })

  function askToDelete(passkey: Passkey) {
    setEditing(null)
    // The server refuses too (409 last_passkey); checking here skips a pointless confirmation.
    if (passkeys.data?.length === 1) setLastOneBlocked(true)
    else setDeleting(passkey)
  }

  return (
    <ListSection title={t.passkeys.title} footer={t.passkeys.caption}>
      {passkeys.isPending ? <SkeletonRows count={2} /> : null}
      {passkeys.isError ? <SectionError onRetry={() => void passkeys.refetch()} /> : null}
      {passkeys.data?.map((passkey) => (
        <ListRow
          key={passkey.id}
          title={passkeyName(passkey)}
          tag={passkey.is_current ? t.passkeys.thisDevice : undefined}
          subtitle={passkeySubtitle(passkey)}
          onClick={() => setEditing(passkey)}
        />
      ))}
      <ListAction onClick={() => add.mutate()} busy={add.isPending}>
        {add.isPending ? <Spinner /> : null}
        {add.isPending ? t.passkeys.adding : t.passkeys.add}
      </ListAction>

      <TextFieldDialog
        open={editing !== null}
        onOpenChange={(open) => !open && setEditing(null)}
        title={editing ? passkeyName(editing) : ''}
        label={t.name}
        initialValue={editing?.device_label ?? ''}
        maxLength={DEVICE_LABEL_MAX}
        requiredMessage={es.validation.deviceNameRequired}
        busy={rename.isPending}
        onSave={(label) => editing && rename.mutate({ id: editing.id, label })}
        destructiveAction={
          editing ? { label: t.passkeys.delete, onClick: () => askToDelete(editing) } : undefined
        }
      />
      <ConfirmDialog
        open={deleting !== null}
        onOpenChange={(open) => !open && setDeleting(null)}
        title={deleting ? t.passkeys.deleteConfirm(passkeyName(deleting)) : ''}
        message={t.passkeys.deleteMessage}
        confirmLabel={es.common.delete}
        destructive
        busy={remove.isPending}
        busyLabel={t.passkeys.deleting}
        onConfirm={() => deleting && remove.mutate(deleting)}
      />
      <NoticeDialog
        open={lastOneBlocked}
        onOpenChange={setLastOneBlocked}
        title={t.passkeys.lastTitle}
        message={t.passkeys.lastMessage}
      />
    </ListSection>
  )
}

// ---- 3. Recuperación ----------------------------------------------------------------------

const RecoverySection = () => {
  const remaining = useQuery(recoveryCodesCountQuery)
  const few = remaining.data !== undefined && remaining.data <= FEW_RECOVERY_CODES_LEFT

  return (
    <ListSection title={t.recovery.title} footer={t.recovery.caption}>
      <ListRow
        title={t.recovery.row}
        to="/account/recovery-codes"
        value={
          remaining.data === undefined ? undefined : (
            <span className={few ? 'text-warning' : undefined}>
              {t.recovery.available(remaining.data)}
            </span>
          )
        }
      />
    </ListSection>
  )
}

// ---- 4. Hogar -----------------------------------------------------------------------------

const HouseholdSection = () => {
  const { data: user } = useSuspenseQuery(sessionQuery)
  const household = useQuery(householdQuery)
  const [now] = useState(() => Date.now()) // when the screen opened; fine for "vencida"

  return (
    <ListSection
      title={household.data ? t.household.title(household.data.name) : t.household.titleLoading}
    >
      {household.isPending ? <SkeletonRows count={2} /> : null}
      {household.isError ? <SectionError onRetry={() => void household.refetch()} /> : null}
      {household.data?.members.map((member) => (
        <ListRow
          key={member.id}
          title={member.display_name}
          tag={member.id === user.id ? t.household.you : undefined}
          subtitle={member.email}
        />
      ))}
      {household.data?.pending_invites.map((invite) => (
        <ListRow
          key={invite.email}
          title={invite.email}
          subtitle={
            Date.parse(invite.expires_at) <= now
              ? t.household.inviteExpired
              : t.household.invitePending(formatShortDate(householdDate(invite.expires_at)))
          }
        />
      ))}
    </ListSection>
  )
}

// Mi cuenta (UI_DESIGN §4.13), pushed from Más. Hogar is a read-only section of this screen.
export const Route = createFileRoute('/_app/account/')({
  component: AccountScreen,
})
