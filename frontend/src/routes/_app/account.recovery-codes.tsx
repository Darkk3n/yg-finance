import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { useEffect, useState } from 'react'

import { reauthenticate } from '../../api/account'
import { generateRecoveryCodes, recoveryCodesCountQuery } from '../../api/recoveryCodes'
import { PrimaryButton } from '../../components/Button'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { ListRow, ListSection, SectionError, SkeletonRows } from '../../components/List'
import { RecoveryCodesView } from '../../components/RecoveryCodesView'
import { Screen } from '../../components/Screen'
import { es } from '../../i18n/es'
import { errorMessage } from '../../lib/errors'
import { notify } from '../../lib/notify'
import { isPasskeyCancelled } from '../../lib/passkeys'
import { FEW_RECOVERY_CODES_LEFT } from '../../lib/recoveryCode'

const t = es.account.recovery

const RecoveryCodesScreen = () => {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const remaining = useQuery(recoveryCodesCountQuery)
  const [confirming, setConfirming] = useState(false)
  // Component state only: the codes never go in the URL or the query cache.
  const [codes, setCodes] = useState<string[] | null>(null)

  const generate = useMutation({
    // Face ID first: generating needs a passkey check in the last 5 minutes (403 otherwise).
    mutationFn: async () => {
      await reauthenticate()
      return generateRecoveryCodes()
    },
    onSuccess: (newCodes) => {
      setConfirming(false)
      setCodes(newCodes)
      queryClient.setQueryData(recoveryCodesCountQuery.queryKey, newCodes.length)
    },
    onError: (error) => {
      setConfirming(false)
      if (!isPasskeyCancelled(error)) notify.error(errorMessage(error))
    },
  })

  if (codes) {
    return <NewCodes codes={codes} onDone={() => void navigate({ to: '/account' })} />
  }

  const few = remaining.data !== undefined && remaining.data <= FEW_RECOVERY_CODES_LEFT

  return (
    <Screen title={es.recoveryCodes.title} back={{ to: '/account', label: es.account.title }}>
      <ListSection footer={t.explanation}>
        {remaining.isPending ? <SkeletonRows count={1} /> : null}
        {remaining.isError ? <SectionError onRetry={() => void remaining.refetch()} /> : null}
        {remaining.data !== undefined ? (
          <ListRow
            title={t.row}
            value={
              <span className={few ? 'text-warning' : undefined}>
                {t.available(remaining.data)}
              </span>
            }
          />
        ) : null}
      </ListSection>

      <PrimaryButton
        onClick={() => setConfirming(true)}
        busy={generate.isPending}
        busyLabel={t.generating}
      >
        {t.generate}
      </PrimaryButton>

      <ConfirmDialog
        open={confirming}
        onOpenChange={setConfirming}
        title={t.generateConfirm}
        message={t.generateMessage}
        confirmLabel={t.generateAction}
        busy={generate.isPending}
        busyLabel={t.generating}
        onConfirm={() => generate.mutate()}
      />
    </Screen>
  )
}

/** The new set, shown once; leaving any way but Listo asks first (RecoveryCodesView). */
const NewCodes = ({ codes, onDone }: { codes: string[]; onDone: () => void }) => {
  useEffect(() => {
    document.title = es.documentTitle(es.recoveryCodes.title)
  }, [])
  return (
    <div className="px-4 pt-3 pb-6">
      <RecoveryCodesView codes={codes} onDone={onDone} />
    </div>
  )
}

// Códigos de recuperación (UI_DESIGN §4.13), pushed from Mi cuenta: the count and
// "Generar códigos nuevos" (confirmation → Face ID → the new codes).
export const Route = createFileRoute('/_app/account/recovery-codes')({
  component: RecoveryCodesScreen,
})
