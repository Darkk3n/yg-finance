import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, createFileRoute, useNavigate } from '@tanstack/react-router'
import { useId, useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

import { ApiError, NetworkError } from '../api/client'
import { INVITE_ERROR_CODES, inviteQuery, registerWithInvite } from '../api/invites'
import { generateRecoveryCodes } from '../api/recoveryCodes'
import { sessionQuery } from '../api/session'
import { AppHeader, AuthLayout } from '../components/AuthLayout'
import { PrimaryButton } from '../components/Button'
import { FieldGroup, TextFieldRow } from '../components/FieldGroup'
import { InstallScreen } from '../components/InstallScreen'
import { RecoveryCodesView } from '../components/RecoveryCodesView'
import { Spinner } from '../components/Spinner'
import { FaceIdIcon } from '../components/icons/FaceIdIcon'
import { es } from '../i18n/es'
import { shouldOfferInstall } from '../lib/device'
import { notify } from '../lib/notify'
import { isPasskeyCancelled } from '../lib/passkeys'

const DISPLAY_NAME_MAX = 30 // users.display_name limit (API and UI_DESIGN §6)

// Client rules for the form (UI_DESIGN §5): checked on submit, then on every change.
const formSchema = z.object({
  displayName: z
    .string()
    .trim()
    .min(1, es.validation.nameRequired)
    .max(DISPLAY_NAME_MAX, es.validation.tooLong(DISPLAY_NAME_MAX)),
})
type FormValues = z.infer<typeof formSchema>

type Step = 'form' | 'codes' | 'install'

function isInviteError(error: unknown): boolean {
  return error instanceof ApiError && INVITE_ERROR_CODES.includes(error.code)
}

const InviteScreen = () => {
  const { token } = Route.useParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [step, setStep] = useState<Step>('form')
  const [inviteGone, setInviteGone] = useState(false)

  const invite = useQuery(inviteQuery(token))
  const codes = useMutation({ mutationFn: generateRecoveryCodes })

  const goHome = () => void navigate({ to: '/', replace: true })
  const afterCodes = () => (shouldOfferInstall() ? setStep('install') : goHome())

  const register = useMutation({
    mutationFn: (values: FormValues) => registerWithInvite(token, values.displayName),
    onSuccess: (user) => {
      queryClient.setQueryData(sessionQuery.queryKey, user)
      setStep('codes')
      codes.mutate() // signing in counts as the passkey check, so no second Face ID prompt
    },
  })

  if (step === 'install') return <InstallScreen onContinue={goHome} />

  if (step === 'codes') {
    if (codes.isSuccess) {
      return (
        <AuthLayout title={es.recoveryCodes.title}>
          <RecoveryCodesView codes={codes.data} onDone={afterCodes} />
        </AuthLayout>
      )
    }
    if (codes.isError) {
      // Network or server error: try again. A 4xx (e.g. the 5-minute check ran out) won't
      // change on retry; the user can generate codes later in Mi cuenta.
      const retryable = !(codes.error instanceof ApiError && codes.error.status < 500)
      return (
        <AuthLayout
          title={es.recoveryCodes.title}
          actions={
            <PrimaryButton onClick={retryable ? () => codes.mutate() : afterCodes}>
              {retryable ? es.common.retry : es.recoveryCodes.continue}
            </PrimaryButton>
          }
        >
          <AppHeader
            heading={es.recoveryCodes.title}
            subtitle={retryable ? es.common.loadError : es.recoveryCodes.failedLater}
          />
        </AuthLayout>
      )
    }
    return (
      <AuthLayout title={es.recoveryCodes.title}>
        <div
          aria-busy="true"
          className="flex flex-1 items-center justify-center gap-2 text-body text-ink-muted"
        >
          <Spinner />
          {es.recoveryCodes.generating}
        </div>
      </AuthLayout>
    )
  }

  if (inviteGone || (invite.isError && isInviteError(invite.error))) {
    return (
      <AuthLayout
        title={es.invite.title}
        actions={
          <Link
            to="/login"
            className="flex min-h-11 items-center self-center text-body text-accent"
          >
            {es.login.title}
          </Link>
        }
      >
        <AppHeader heading={es.appName} subtitle={es.invite.invalid} />
      </AuthLayout>
    )
  }

  if (invite.isError) {
    const rateLimited = invite.error instanceof ApiError && invite.error.code === 'rate_limited'
    return (
      <AuthLayout
        title={es.invite.title}
        actions={
          <PrimaryButton onClick={() => void invite.refetch()} busy={invite.isFetching}>
            {es.common.retry}
          </PrimaryButton>
        }
      >
        <AppHeader
          heading={es.appName}
          subtitle={rateLimited ? es.errors.rateLimited : es.common.loadError}
        />
      </AuthLayout>
    )
  }

  if (invite.isPending) {
    return (
      <AuthLayout title={es.invite.title}>
        <div aria-busy="true" />
      </AuthLayout>
    )
  }

  return (
    <InviteForm
      householdName={invite.data.household_name}
      email={invite.data.email}
      pending={register.isPending}
      onSubmit={(values, form) =>
        register.mutate(values, {
          onError: (error) => {
            if (isPasskeyCancelled(error)) return // the form stays as it was
            if (isInviteError(error)) {
              setInviteGone(true) // used or expired meanwhile
              return
            }
            if (
              error instanceof ApiError &&
              error.body?.fields?.some((field) => field.field === 'display_name')
            ) {
              form.setError(
                'displayName',
                { message: es.validation.nameRequired },
                { shouldFocus: true },
              )
              return
            }
            if (error instanceof NetworkError) notify.error(es.errors.offline)
            else if (error instanceof ApiError && error.code === 'rate_limited') {
              notify.error(es.errors.rateLimited)
            } else notify.error(es.invite.passkeyFailed)
          },
        })
      }
    />
  )
}

interface InviteFormProps {
  householdName: string
  email: string
  pending: boolean
  onSubmit: (values: FormValues, form: ReturnType<typeof useForm<FormValues>>) => void
}

const InviteForm = ({ householdName, email, pending, onSubmit }: InviteFormProps) => {
  const formId = useId()
  const nameErrorId = useId()
  // React Hook Form ≈ a form model with validation state; `register` wires an input to it.
  const form = useForm<FormValues>({
    resolver: zodResolver(formSchema),
    mode: 'onSubmit',
    reValidateMode: 'onChange',
    defaultValues: { displayName: '' },
  })
  const nameError = form.formState.errors.displayName?.message

  return (
    <AuthLayout
      title={es.invite.title}
      actions={
        <>
          {/* Outside the <form> (pinned to the bottom), linked to it with the `form` attribute. */}
          <PrimaryButton
            type="submit"
            form={formId}
            icon={<FaceIdIcon />}
            busy={pending}
            busyLabel={es.invite.creating}
          >
            {es.invite.create}
          </PrimaryButton>
          <p className="text-center text-table text-ink-muted">{es.invite.codesNext}</p>
        </>
      }
    >
      <div className="flex flex-col items-center gap-3 text-center">
        <img src="/favicon.svg" alt="" width={72} height={72} className="size-18" />
        <h1 className="text-title-lg">{es.invite.heading}</h1>
        <p className="text-body text-ink-muted">
          {es.invite.introBefore}
          <strong className="font-semibold text-ink">{householdName}</strong>
          {es.invite.introAfter}
        </p>
      </div>

      <form id={formId} noValidate onSubmit={form.handleSubmit((values) => onSubmit(values, form))}>
        <fieldset disabled={pending}>
          <FieldGroup errors={nameError ? [{ id: nameErrorId, message: nameError }] : []}>
            <TextFieldRow
              label={es.invite.name}
              placeholder={es.invite.namePlaceholder}
              autoComplete="nickname"
              enterKeyHint="done"
              maxLength={DISPLAY_NAME_MAX}
              aria-required="true"
              errorId={nameError ? nameErrorId : undefined}
              {...form.register('displayName')}
            />
            <TextFieldRow label={es.invite.email} value={email} readOnly />
          </FieldGroup>
        </fieldset>
      </form>
    </AuthLayout>
  )
}

// Aceptar invitación (UI_DESIGN §4.14), opened from the link the CLI prints.
// Steps: form → Face ID → new recovery codes → (iPhone/iPad Safari: install screen) → Inicio.
export const Route = createFileRoute('/invite/$token')({
  component: InviteScreen,
})
