import { createFileRoute } from '@tanstack/react-router'

import { PaymentMethodSheet } from '../../components/PaymentMethodSheet'

const NewPaymentMethod = () => {
  return <PaymentMethodSheet />
}

// Nueva tarjeta (UI_DESIGN §4.10): a sheet over the Tarjetas list (its parent route).
export const Route = createFileRoute('/_app/payment-methods/new')({
  component: NewPaymentMethod,
})
