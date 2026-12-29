import { createFileRoute } from '@tanstack/react-router'

import { IncomeSheetLoader } from '../../components/IncomeSheetLoader'

const NewIncome = () => <IncomeSheetLoader />

// Nuevo ingreso (UI_DESIGN §4.7): a sheet over the Ingresos list (its parent route).
export const Route = createFileRoute('/_app/incomes/new')({
  component: NewIncome,
})
