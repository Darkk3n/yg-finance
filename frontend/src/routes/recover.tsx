import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, createFileRoute, redirect, useNavigate } from '@tanstack/react-router'
import { useId, useState, type ChangeEvent } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

import { ApiError, NetworkError } from '../api/client'
import { recoverAccess } from '../api/recoveries'
import { sessionQuery } from '../api/session'
import { AuthLayout } from '../components/AuthLayout'
import { PrimaryButton } from '../components/Button'
import { FieldGroup, TextFieldRow, type FieldError } from '../components/FieldGroup'
import { InstallScreen } from '../components/InstallScreen'
import { FaceIdIcon } from '../components/icons/FaceIdIcon'
import { es } from '../i18n/es'
import { shouldOfferInstall } from '../lib/device'
import { notify } from '../lib/notify'
import { isPasskeyAlreadyOnDevice, isPasskeyCancelled } from '../lib/passkeys'
import { RECOVERY_CODE_LENGTH, formatRecoveryCode, recoveryCodeLength } from '../lib/recoveryCode'

// The API's limit (backend/app/schemas/auth.py): a longer email can't match anything anyway.
const EMAIL_MAX = 254
const CODE_INPUT_MAX = RECOVERY_CODE_LENGTH + 1 // "xxxx-xxxx"

const formSchema = z.object({
  email: z.string().trim().min(1, es.validation.emailRequired).max(EMAIL_MAX),
  // Already formatted as "xxxx-xxxx" while typing (formatRecoveryCode); only the length is left.
  recoveryCode: z
    .string()
    .min(1, es.validation.codeRequired)
    .refine((code) => recoveryCodeLength(code) === RECOVERY_CODE_LENGTH, {
      message: es.validation.codeLength(RECOVERY_CODE_LENGTH),
    }),
})
type FormValues = z.infer<typeof formSchema>

/** A wrong email or code. A too-long value (422 validation_error) can't be a real one either. */
function isWrongEmailOrCode(error: unknown): boolean {
  return (
    error instanceof ApiError &&
    (error.code === 'invalid_recovery_code' || error.code === 'validation_error')
  )
}

function recoverErrorMessage(error: unknown): string {
  if (error instanceof NetworkError) return es.errors.offline
  if (error instanceof ApiError && error.code === 'rate_limited') return es.errors.rateLimited
  if (isPasskeyAlreadyOnDevice(error)) return es.recover.alreadyOnDevice
  return es.recover.failed
}

const RecoverScreen = () => {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [codesLeft, setCodesLeft] = useState<number | null>(null) // set once recovered

  const finish = (remaining: number) => {
    notify.success(es.recover.codesLeft(remaining))
    void navigate({ to: '/', replace: true })
  }

  const recover = useMutation({
    mutationFn: (values: FormValues) => recoverAccess(values.email, values.recoveryCode),
    onSuccess: ({ recovery_codes_remaining: remaining, ...user }) => {
      queryClient.setQueryData(sessionQuery.queryKey, user)
      if (shouldOfferInstall()) setCodesLeft(remaining)
      else finish(remaining)
    },
  })

  if (codesLeft !== null) return <InstallScreen onContinue={() => finish(codesLeft)} />

  return (
    <RecoverForm
      pending={recover.isPending}
      onSubmit={(values, form) =>
        recover.mutate(values, {
          onError: (error) => {
            if (isPasskeyCancelled(error)) return // the form stays as it was
            if (isWrongEmailOrCode(error)) {
              // One message for both fields: never say which of the two was wrong.
              form.setError('root.server', { message: es.recover.invalid })
              form.setFocus('recoveryCode')
              return
            }
            notify.error(recoverErrorMessage(error))
          },
        })
      }
    />
  )
}

interface RecoverFormProps {
  pending: boolean
  onSubmit: (values: FormValues, form: ReturnType<typeof useForm<FormValues>>) => void
}

const RecoverForm = ({ pending, onSubmit }: RecoverFormProps) => {
  const formId = useId()
  const emailErrorId = useId()
  const codeErrorId = useId()
  const serverErrorId = useId()
  const form = useForm<FormValues>({
    resolver: zodResolver(formSchema),
    mode: 'onSubmit',
    reValidateMode: 'onChange',
    defaultValues: { email: '', recoveryCode: '' },
  })
  const { errors } = form.formState
  const serverError = errors.root?.server?.message
  // `root` errors are cleared on the next submit; also clear it as soon as either field changes.
  const clearServerError = () => {
    if (serverError) form.clearErrors('root.server')
  }

  const messages: FieldError[] = []
  if (errors.email?.message) messages.push({ id: emailErrorId, message: errors.email.message })
  if (errors.recoveryCode?.message) {
    messages.push({ id: codeErrorId, message: errors.recoveryCode.message })
  }
  if (serverError) messages.push({ id: serverErrorId, message: serverError })

  const emailField = form.register('email', { onChange: clearServerError })
  const codeField = form.register('recoveryCode')
  const onCodeChange = (event: ChangeEvent<HTMLInputElement>) => {
    // Rewrite the input before React Hook Form reads it, so typing and pasting both end up as
    // "xxxx-xxxx" (the caret goes to the end, fine for 8 characters).
    event.target.value = formatRecoveryCode(event.target.value)
    clearServerError()
    return codeField.onChange(event)
  }

  return (
    <AuthLayout
      title={es.recover.title}
      actions={
        <>
          <PrimaryButton
            type="submit"
            form={formId}
            icon={<FaceIdIcon />}
            busy={pending}
            busyLabel={es.recover.creating}
          >
            {es.recover.continue}
          </PrimaryButton>
          <Link
            to="/login"
            className="flex min-h-11 items-center self-center text-body text-accent"
          >
            {es.common.back(es.login.title)}
          </Link>
        </>
      }
    >
      <div className="flex flex-col gap-2">
        <h1 className="text-title-lg">{es.recover.title}</h1>
        <p className="text-body text-ink-muted">{es.recover.caption}</p>
      </div>

      <form id={formId} noValidate onSubmit={form.handleSubmit((values) => onSubmit(values, form))}>
        <fieldset disabled={pending} className="flex flex-col gap-1.5">
          <FieldGroup errors={messages}>
            <TextFieldRow
              label={es.recover.email}
              placeholder={es.recover.emailPlaceholder}
              type="email"
              inputMode="email"
              autoComplete="email"
              autoCapitalize="none"
              autoCorrect="off"
              spellCheck={false}
              enterKeyHint="next"
              maxLength={EMAIL_MAX}
              aria-required="true"
              errorId={errors.email ? emailErrorId : serverError ? serverErrorId : undefined}
              {...emailField}
            />
            <TextFieldRow
              label={es.recover.code}
              placeholder={es.recover.codePlaceholder}
              autoComplete="off"
              autoCapitalize="none"
              autoCorrect="off"
              spellCheck={false}
              enterKeyHint="go"
              maxLength={CODE_INPUT_MAX}
              aria-required="true"
              className="font-mono tracking-wide"
              errorId={errors.recoveryCode ? codeErrorId : serverError ? serverErrorId : undefined}
              {...codeField}
              onChange={onCodeChange}
            />
          </FieldGroup>
          <p className="px-3.5 text-caption text-ink-muted">{es.recover.codeCaption}</p>
        </fieldset>
      </form>
    </AuthLayout>
  )
}

// Recuperar acceso (UI_DESIGN §4.14), linked from the login screen.
// Steps: email + code → Face ID → (iPhone/iPad Safari: install screen) → Inicio with a toast
// saying how many codes are left. The "few codes left" card on Inicio comes with Inicio (step 5+).
export const Route = createFileRoute('/recover')({
  beforeLoad: async ({ context }) => {
    // Already signed in: nothing to recover (they can add a passkey from Mi cuenta).
    const user = await context.queryClient.ensureQueryData(sessionQuery).catch(() => undefined)
    if (user) throw redirect({ to: '/' })
  },
  component: RecoverScreen,
})
