import { createFileRoute } from '@tanstack/react-router'

import { Screen } from '../../components/Screen'
import { es } from '../../i18n/es'

const HomeScreen = () => {
  return (
    <Screen title={es.nav.home}>
      <p className="text-ink-muted">{es.placeholder.comingInStep(5)}</p>
    </Screen>
  )
}

export const Route = createFileRoute('/_app/')({
  component: HomeScreen,
})
