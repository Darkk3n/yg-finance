import { createFileRoute } from '@tanstack/react-router'

import { Screen } from '../../components/Screen'
import { es } from '../../i18n/es'

export const Route = createFileRoute('/_app/forecast')({
  component: ForecastScreen,
})

function ForecastScreen() {
  return (
    <Screen title={es.nav.forecast}>
      <p className="text-ink-muted">{es.placeholder.comingInStep(6)}</p>
    </Screen>
  )
}
