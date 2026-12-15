/**
 * The `next` search param of /login, if it is a path inside this app; otherwise undefined.
 * Rejects absolute and protocol-relative URLs (`https://evil.com`, `//evil.com`, `/\evil.com`),
 * so a crafted login link can't send the user to another site after signing in.
 */
export function safeNextPath(value: unknown): string | undefined {
  if (typeof value !== 'string') return undefined
  if (!value.startsWith('/') || value.startsWith('//') || value.startsWith('/\\')) return undefined
  return value
}
