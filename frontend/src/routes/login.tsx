import { createFileRoute } from '@tanstack/react-router'

import { Screen } from '../components/Screen'
import { es } from '../i18n/es'

// Full-screen flow without the tab bar (UI_DESIGN §4.14). Built in step 2.
export const Route = createFileRoute('/login')({
  component: LoginScreen,
})

function LoginScreen() {
  return (
    <Screen title={es.login.title}>
      <p className="text-ink-muted">{es.placeholder.comingInStep(2)}</p>
    </Screen>
  )
}
