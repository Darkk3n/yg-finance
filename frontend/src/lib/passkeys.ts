// Browser side of the passkey flows (@simplewebauthn/browser). The server sends WebAuthn options
// as plain JSON objects; these helpers hand them to the browser and return the JSON to send back.
import {
  startAuthentication,
  startRegistration,
  type PublicKeyCredentialCreationOptionsJSON,
  type PublicKeyCredentialRequestOptionsJSON,
} from '@simplewebauthn/browser'

type Json = Record<string, unknown>

/** Face ID / Touch ID / the browser's passkey picker, for login and reauth. */
export async function getPasskeyCredential(options: Json): Promise<Json> {
  const credential = await startAuthentication({
    optionsJSON: options as unknown as PublicKeyCredentialRequestOptionsJSON,
  })
  return credential as unknown as Json
}

/** Create a new passkey on this device (registration, recovery, adding a device). */
export async function createPasskeyCredential(options: Json): Promise<Json> {
  const credential = await startRegistration({
    optionsJSON: options as unknown as PublicKeyCredentialCreationOptionsJSON,
  })
  return credential as unknown as Json
}

/**
 * Registration refused because this device already holds one of the user's passkeys (the server
 * lists them in `excludeCredentials`). simplewebauthn keeps the browser's `InvalidStateError`.
 */
export function isPasskeyAlreadyOnDevice(error: unknown): boolean {
  return error instanceof Error && error.name === 'InvalidStateError'
}

/**
 * The user closed the prompt (or it timed out): not an error to show (UI_DESIGN §4.14).
 * Browsers report both as `NotAllowedError`; simplewebauthn keeps that name.
 */
export function isPasskeyCancelled(error: unknown): boolean {
  return error instanceof Error && (error.name === 'NotAllowedError' || error.name === 'AbortError')
}
