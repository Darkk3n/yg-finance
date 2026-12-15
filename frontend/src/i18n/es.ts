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

  invite: {
    title: 'Aceptar invitación',
    heading: 'Te invitaron a Finanzas YG',
    // "Hogar <b>Casa</b>. Crea tu llave…": split around the household name, which is bold.
    introBefore: 'Hogar ',
    introAfter: '. Crea tu llave de acceso para entrar con Face ID, sin contraseña.',
    name: 'Tu nombre',
    namePlaceholder: 'Cómo te verá la otra persona',
    email: 'Correo',
    create: 'Crear llave de acceso',
    creating: 'Creando llave de acceso…',
    codesNext: 'Después te daremos 10 códigos de recuperación para guardar.',
    invalid: 'Esta invitación ya no es válida. Pide una nueva.',
    passkeyFailed: 'No se pudo crear la llave de acceso. Intenta de nuevo.',
  },

  recoveryCodes: {
    title: 'Códigos de recuperación',
    caption:
      'Si pierdes todos tus dispositivos, entras con uno de estos códigos y registras una llave de acceso nueva. Cada código sirve una sola vez.',
    warning: 'Solo los verás esta vez. Guárdalos en tu gestor de contraseñas o en un lugar seguro.',
    generating: 'Generando códigos…',
    copy: 'Copiar',
    copied: 'Códigos copiados',
    share: 'Compartir…',
    shareTitle: 'Códigos de recuperación · Finanzas YG',
    saved: 'Ya los guardé',
    done: 'Listo',
    leaveTitle: '¿Ya guardaste tus códigos?',
    leaveMessage: 'No podrás volver a verlos.',
    leave: 'Salir',
    stay: 'Ver los códigos',
    // Registration worked but the codes couldn't be created (e.g. the 5-minute check expired).
    failedLater: 'No se pudieron generar tus códigos. Genéralos después en Mi cuenta.',
    continue: 'Continuar',
  },

  install: {
    title: 'Agrégala a tu pantalla de inicio',
    caption:
      'Así se abre como una app, a pantalla completa. Al abrirla desde el ícono, entra una vez con tu llave de acceso.',
    // Each step: text before, bold part, text after.
    steps: [
      ['Toca ', 'Compartir', ' en la barra de Safari'],
      ['Elige ', 'Agregar a inicio', ''],
      ['Toca ', 'Agregar', ''],
    ],
    notNow: 'Ahora no',
  },

  validation: {
    nameRequired: 'Escribe un nombre',
    emailRequired: 'Escribe tu correo',
    codeRequired: 'Escribe un código',
    codeLength: (n: number) => `Escribe los ${n} caracteres del código`,
    tooLong: (max: number) => `Usa máximo ${max} caracteres`,
  },

  recover: {
    title: 'Recuperar acceso',
    caption:
      'Escribe tu correo y uno de tus códigos de recuperación. Luego crearás una llave de acceso nueva en este dispositivo.',
    email: 'Correo',
    emailPlaceholder: 'tu@correo.com',
    code: 'Código',
    codePlaceholder: 'xxxx-xxxx',
    codeCaption: 'Al crear la llave de acceso, el código queda usado y ya no sirve.',
    continue: 'Continuar',
    creating: 'Creando llave de acceso…',
    invalid: 'Correo o código incorrecto',
    // This device still has a passkey of the user: they can just sign in with it.
    alreadyOnDevice: 'Este dispositivo ya tiene tu llave de acceso. Entra con ella.',
    failed: 'No se pudo crear la llave de acceso. Intenta de nuevo.',
    codesLeft: (n: number) =>
      n === 0
        ? 'Ya no te quedan códigos. Genera nuevos en Mi cuenta.'
        : n === 1
          ? 'Te queda 1 código'
          : `Te quedan ${n} códigos`,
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
