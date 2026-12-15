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
    back: (to: string) => `‹ ${to}`,
    dismiss: 'Cerrar aviso',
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
    tagline: 'Las finanzas de la casa, quincena por quincena.',
    signIn: 'Entrar con llave de acceso',
    signingIn: 'Entrando…',
    lostDevices: '¿Perdiste tus dispositivos? Usa un código',
    sessionEnded: 'Tu sesión terminó. Entra de nuevo para seguir donde estabas.',
    failed: 'No se pudo entrar. Intenta de nuevo.',
  },

  recover: {
    title: 'Recuperar acceso',
  },

  account: {
    logOut: 'Cerrar sesión',
    loggingOut: 'Cerrando sesión…',
    logOutConfirm: '¿Cerrar sesión en este dispositivo?',
  },

  // API error codes and failures without a field (UI_DESIGN §5).
  errors: {
    generic: 'Algo salió mal. Intenta de nuevo.',
    offline: 'Sin conexión. Revisa tu internet e intenta de nuevo.',
    rateLimited: 'Demasiados intentos. Espera unos minutos.',
  },

  placeholder: {
    comingInStep: (step: number) => `Esta pantalla se construye en el paso ${step}.`,
  },

  documentTitle: (screen: string) => `${screen} · Finanzas YG`,
} as const
