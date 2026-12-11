// All user-visible text (CLAUDE.md language rules, UI_DESIGN §9). Keys in English, values in Spanish.
// Strings with values are typed functions; plurals too.

export const es = {
  appName: 'Finanzas YG',

  nav: {
    home: 'Inicio',
    expenses: 'Gastos',
    newExpense: 'Nuevo gasto',
    forecast: 'Pronóstico',
    more: 'Más',
    mainNavigation: 'Navegación principal',
  },

  common: {
    save: 'Guardar',
    saveChanges: 'Guardar cambios',
    saving: 'Guardando…',
    cancel: 'Cancelar',
    retry: 'Reintentar',
    understood: 'Entendido',
    loadError: 'No se pudo cargar',
  },

  dates: {
    today: 'Hoy',
    yesterday: 'Ayer',
    monthsShort: [
      'ene',
      'feb',
      'mar',
      'abr',
      'may',
      'jun',
      'jul',
      'ago',
      'sep',
      'oct',
      'nov',
      'dic',
    ],
    monthsLong: [
      'enero',
      'febrero',
      'marzo',
      'abril',
      'mayo',
      'junio',
      'julio',
      'agosto',
      'septiembre',
      'octubre',
      'noviembre',
      'diciembre',
    ],
  },

  expenses: {
    groupCards: 'Tarjetas',
    groupCash: 'Efectivo / débito',
    count: (n: number) => (n === 1 ? '1 gasto' : `${n} gastos`),
  },

  login: {
    title: 'Iniciar sesión',
  },

  placeholder: {
    comingInStep: (step: number) => `Esta pantalla se construye en el paso ${step}.`,
  },

  documentTitle: (screen: string) => `${screen} · Finanzas YG`,
} as const
