import { createFileRoute } from '@tanstack/react-router'

import { IncomeSheetLoader } from '../../components/IncomeSheetLoader'

const EditIncome = () => {
  const { incomeId } = Route.useParams()
  return <IncomeSheetLoader incomeId={incomeId} />
}

// Editar ingreso (UI_DESIGN §4.7): a sheet over the Ingresos list (its parent route).
export const Route = createFileRoute('/_app/incomes/$incomeId')({
  component: EditIncome,
})
