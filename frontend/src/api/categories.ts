// Categories (UI_DESIGN §4.12): `/api/categories`, always in the household's order.
import { queryOptions } from '@tanstack/react-query'

import { api, unwrap } from './client'
import type { components } from './schema.gen'

export type Category = components['schemas']['CategoryRead']

export const categoriesQuery = queryOptions({
  queryKey: ['categories'],
  queryFn: async () => (await unwrap(api.GET('/api/categories'))).items,
})

/** Added at the end of the list. A name already used: 409 `category_name_taken`. */
export function createCategory(name: string): Promise<Category> {
  return unwrap(api.POST('/api/categories', { body: { name } }))
}

export function renameCategory(id: string, name: string): Promise<Category> {
  return unwrap(
    api.PATCH('/api/categories/{category_id}', {
      params: { path: { category_id: id } },
      body: { name },
    }),
  )
}

/** `ids`: every category exactly once; if the list changed meanwhile, 409 `category_order_outdated`. */
export function reorderCategories(ids: string[]): Promise<Category[]> {
  return unwrap(api.PUT('/api/categories/order', { body: { ids } })).then((list) => list.items)
}

/** Blocked while a fund covers it or a budget uses it: 409 `category_in_use`. */
export async function deleteCategory(id: string): Promise<void> {
  await unwrap(
    api.DELETE('/api/categories/{category_id}', { params: { path: { category_id: id } } }),
  )
}
