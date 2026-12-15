import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'

import { ApiError, type User } from '../api/client'
import { devSignIn } from '../api/dev'
import { es } from '../i18n/es'
import { errorMessage } from '../lib/errors'
import { notify } from '../lib/notify'
import { TextFieldDialog } from './TextFieldDialog'

const EMAIL_MAX = 254

/**
 * Local development only: sign in as any user by email, without a passkey. Rendered only when
 * `import.meta.env.DEV` (pnpm dev); the backend also needs DEV_LOGIN=true, else it answers 404.
 */
export const DevSignIn = ({ onSignedIn }: { onSignedIn: (user: User) => void }) => {
  const [open, setOpen] = useState(false)

  const signIn = useMutation({
    mutationFn: devSignIn,
    onSuccess: (user) => {
      setOpen(false)
      onSignedIn(user)
    },
    onError: (error) => {
      notify.error(
        error instanceof ApiError && error.status === 404
          ? es.login.devUnknownUser
          : errorMessage(error),
      )
    },
  })

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="flex min-h-11 items-center self-center text-table text-ink-muted underline"
      >
        {es.login.devSignIn}
      </button>
      <TextFieldDialog
        open={open}
        onOpenChange={setOpen}
        title={es.login.devTitle}
        label={es.login.devEmail}
        initialValue=""
        inputType="email"
        maxLength={EMAIL_MAX}
        requiredMessage={es.login.devEmailRequired}
        saveLabel={es.login.devAction}
        busyLabel={es.login.signingIn}
        busy={signIn.isPending}
        onSave={(email) => signIn.mutate(email)}
      />
    </>
  )
}
