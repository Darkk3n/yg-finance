import { createFileRoute } from '@tanstack/react-router'

import { Screen } from '../../components/Screen'
import { es } from '../../i18n/es'

export const Route = createFileRoute('/_app/more')({
  component: MoreScreen,
})

function MoreScreen() {
  return (
    <Screen title={es.nav.more}>
      <p className="text-ink-muted">{es.placeholder.comingInStep(3)}</p>
    </Screen>
  )
}
