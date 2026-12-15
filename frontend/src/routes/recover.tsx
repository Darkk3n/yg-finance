import { Link, createFileRoute } from '@tanstack/react-router'

import { AuthLayout } from '../components/AuthLayout'
import { es } from '../i18n/es'

const RecoverScreen = () => {
  return (
    <AuthLayout
      title={es.recover.title}
      actions={
        <Link to="/login" className="flex min-h-11 items-center self-center text-body text-accent">
          {es.common.back(es.login.title)}
        </Link>
      }
    >
      <h1 className="text-title-lg">{es.recover.title}</h1>
      <p className="text-ink-muted">{es.placeholder.comingInStep(2)}</p>
    </AuthLayout>
  )
}

// Recuperar acceso (UI_DESIGN §4.14). Built in step 2f.3.
export const Route = createFileRoute('/recover')({
  component: RecoverScreen,
})
