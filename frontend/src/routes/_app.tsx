import { createFileRoute } from '@tanstack/react-router'

import { AppShell } from '../components/AppShell'

// Pathless layout: every screen with the tab bar / sidebar lives under src/routes/_app/.
// The signed-in check (beforeLoad → /login?next=…) is added in build step 2.
export const Route = createFileRoute('/_app')({
  component: AppShell,
})
