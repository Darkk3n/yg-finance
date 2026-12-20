// Cards ("tarjetas", UI_DESIGN §4.10): `/api/payment-methods`.
import { queryOptions } from '@tanstack/react-query'

import { api, unwrap } from './client'
import type { components } from './schema.gen'

export type PaymentMethod = components['schemas']['PaymentMethodRead']
export type PaymentMethodCreate = components['schemas']['PaymentMethodCreate']
export type PaymentMethodUpdate = components['schemas']['PaymentMethodUpdate']
export type PaymentMethodKind = PaymentMethod['kind']

/** Every card, archived ones included, by quincena then name. The edit sheet reads from it too. */
export const paymentMethodsQuery = queryOptions({
  queryKey: ['payment-methods'],
  queryFn: async () => (await unwrap(api.GET('/api/payment-methods'))).items,
})

export function createPaymentMethod(body: PaymentMethodCreate): Promise<PaymentMethod> {
  return unwrap(api.POST('/api/payment-methods', { body }))
}

/** Only the fields sent change (API.md §3). `{ is_active: false }` archives. */
export function updatePaymentMethod(id: string, body: PaymentMethodUpdate): Promise<PaymentMethod> {
  return unwrap(
    api.PATCH('/api/payment-methods/{payment_method_id}', {
      params: { path: { payment_method_id: id } },
      body,
    }),
  )
}

/** Only for a card with nothing recorded on it (`can_delete`); else 409. */
export async function deletePaymentMethod(id: string): Promise<void> {
  await unwrap(
    api.DELETE('/api/payment-methods/{payment_method_id}', {
      params: { path: { payment_method_id: id } },
    }),
  )
}
