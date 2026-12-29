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
    delete: 'Eliminar',
    loadError: 'No se pudo cargar',
    back: (to: string) => `‹ ${to}`,
    dismiss: 'Cerrar aviso',
    choose: 'Elegir',
    add: 'Agregar',
    shortMonthDay: 'Si el mes es más corto, cuenta el último día.',
    // Closing a sheet with edited fields (UI_DESIGN §5).
    discardTitle: '¿Descartar los cambios?',
    discard: 'Descartar',
    keepEditing: 'Seguir editando',
  },

  dates: {
    today: 'Hoy',
    yesterday: 'Ayer',
    daysAgo: (n: number) => `hace ${n} días`,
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
    // The button only appears in `pnpm dev` (needs DEV_LOGIN=true in the backend .env).
    devSignIn: 'Entrar sin llave de acceso (desarrollo)',
    devTitle: 'Entrar como…',
    devEmail: 'Correo',
    devEmailRequired: 'Escribe el correo de un usuario',
    devAction: 'Entrar',
    devUnknownUser: 'No hay un usuario con ese correo (o DEV_LOGIN está apagado).',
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
    deviceNameRequired: 'Escribe un nombre para la llave de acceso',
    codeLength: (n: number) => `Escribe los ${n} caracteres del código`,
    payHalfRequired: 'Elige cuándo se paga',
    cutDayRequired: 'Elige el día de corte',
    dueDayRequired: 'Elige la fecha límite de pago',
    amountRequired: 'Escribe un monto mayor a $0',
    amountInvalid: 'Escribe el monto en pesos, con máximo dos decimales',
    receivedHalfRequired: 'Elige cuándo se recibe',
    endBeforeStart: 'Elige un mes igual o posterior a Desde',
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

  // Code values → labels (UI_DESIGN §9 "Enum labels").
  enums: {
    recurrence: { every_pay_period: 'Cada quincena', monthly: 'Mensual', one_time: 'Una vez' },
    recurrenceDetail: {
      every_pay_period: 'Cada quincena',
      monthly: 'Mensual',
      one_time: 'Una sola vez',
    },
    amountSuffix: { every_pay_period: 'por quincena', monthly: 'por mes', one_time: undefined },
    payHalf: { 1: '15', 2: 'Fin de mes' },
  },

  // Form controls shared by several screens (UI_DESIGN §5).
  fields: {
    amount: 'Monto',
    amountPlaceholder: '$0.00',
    notes: 'Notas',
    noEnd: 'Sin fin',
    previousYear: 'Año anterior',
    nextYear: 'Año siguiente',
    category: 'Categoría',
    noCategory: 'Sin categoría',
  },

  // Shared by Ingresos and Gastos fijos (§4.7).
  recurrence: {
    label: 'Frecuencia',
    from: 'Desde',
    to: 'Hasta',
    month: 'Mes',
    since: (month: string) => `desde ${month}`,
    until: (month: string) => `hasta ${month}`,
    endedGroup: (n: number) => `Terminados (${n})`,
    history: 'Historial',
  },

  amountChange: {
    title: '¿Cambió el monto?',
    message: (from: string, to: string) =>
      `De ${from} a ${to}. El monto anterior queda en el historial y el Pronóstico usa el nuevo desde el mes que elijas.`,
    startingFrom: 'A partir de',
    changeFrom: (month: string) => `Cambiar desde ${month}`,
    correct: 'Corregir: era un error de captura',
  },

  incomes: {
    title: 'Ingresos',
    caption:
      'Cada ingreso cuenta en el Pronóstico de quien lo recibe. Es opcional: sin ingresos, Inicio y Pronóstico muestran solo gastos.',
    add: 'Agregar ingreso',
    empty: 'Aún no hay ingresos',
    yours: 'Tuyos',
    noneRegistered: 'Sin ingresos registrados',
    noneYours: 'Tu Pronóstico muestra solo tus gastos.',
    noneTheirs: 'Su Pronóstico muestra solo sus gastos.',
    newTitle: 'Nuevo ingreso',
    editTitle: 'Editar ingreso',
    name: 'Nombre',
    namePlaceholder: 'Sueldo, vales de despensa…',
    receivedBy: 'Lo recibe',
    me: 'Yo',
    payHalf: 'Se recibe el',
    saved: 'Ingreso guardado',
    delete: 'Eliminar ingreso',
    deleteConfirm: (name: string) => `¿Eliminar «${name}»?`,
    deleteMessage:
      'Solo para un ingreso agregado por error: también desaparece de las quincenas pasadas. Para terminarlo, elige un mes en “Hasta”.',
    deleting: 'Eliminando…',
    deleted: 'Ingreso eliminado',
    notFound: 'Este ingreso ya no existe.',
    outdated: 'Este ingreso cambió en otro dispositivo. Ábrelo de nuevo desde la lista.',
  },

  more: {
    planning: 'Planeación',
    settings: 'Configuración',
    account: 'Cuenta',
    version: (version: string) => `Finanzas YG · versión ${version}`,
  },

  categories: {
    title: 'Categorías',
    caption: 'Toca una para cambiarle el nombre.',
    editCaption: 'Arrastra para cambiar el orden en que aparecen.',
    edit: 'Editar',
    done: 'Listo',
    add: 'Agregar categoría',
    empty: 'Aún no hay categorías',
    coveredBy: (fund: string) => `La cubre el fondo ${fund}`,
    newTitle: 'Nueva categoría',
    renameTitle: 'Cambiar nombre',
    name: 'Nombre',
    nameTaken: 'Ya existe una categoría con ese nombre',
    added: 'Categoría agregada',
    renamed: 'Categoría guardada',
    orderSaved: 'Orden guardado',
    orderOutdated: 'La lista cambió en otro dispositivo. Revisa el orden y vuelve a intentarlo.',
    move: (name: string) => `Mover ${name}`,
    moveHint: 'Usa las flechas arriba y abajo para moverla.',
    deleteLabel: (name: string) => `Eliminar ${name}`,
    deleteConfirm: (name: string) => `¿Eliminar «${name}»?`,
    deleteMessage: 'Ya no aparecerá al registrar gastos. Los gastos que ya la tienen la conservan.',
    deleting: 'Eliminando…',
    deleted: 'Categoría eliminada',
    inUseTitle: 'No se puede eliminar',
    inUseFund: (name: string, fund: string) =>
      `${name} la cubre el fondo ${fund}. Cambia o termina el fondo antes de eliminarla.`,
    inUseBudget: (name: string) => `${name} tiene un presupuesto. Termínalo antes de eliminarla.`,
  },

  paymentMethods: {
    title: 'Tarjetas',
    caption: 'Cada tarjeta se paga siempre en la misma quincena.',
    add: 'Agregar tarjeta',
    empty: 'Aún no tienes tarjetas',
    groups: { 1: 'Se pagan el 15', 2: 'Se pagan a fin de mes' },
    archivedGroup: (n: number) => `Archivadas (${n})`,
    kinds: { credit_card: 'Crédito', store_card: 'Departamental' },
    rowDetail: (kind: string, cut: number, due: number) =>
      `${kind} · corta el ${cut} · límite el ${due}`,
    newTitle: 'Nueva tarjeta',
    editTitle: 'Editar tarjeta',
    name: 'Nombre',
    namePlaceholder: 'BBVA, Liverpool…',
    kind: 'Tipo',
    payHalf: 'Se paga',
    payHalfOptions: { 1: 'El 15', 2: 'A fin de mes' },
    cutDay: 'Día de corte',
    dueDay: 'Fecha límite de pago',
    daysCaption:
      'Vienen en tu estado de cuenta. Una compra hecha el día de corte ya pasa al siguiente.',
    previewTitle: 'Así se pagan tus compras',
    previewRange: (from: string, to: string) => `Del ${from} al ${to}`,
    previewPaid: (paid: string, due: string) => `se pagan el ${paid} · vence el ${due}`,
    lateTitle: 'Pagarías tarde',
    lateMessage: (closes: string, due: string, paid: string) =>
      `El estado de cuenta que corta el ${closes} vence el ${due}, pero lo pagarías hasta el ${paid}.`,
    // `half` is the other quincena: 1 → "el 15", 2 → "a fin de mes".
    lateHint: (half: 1 | 2, date: string) =>
      `Si se paga ${half === 1 ? 'el 15' : 'a fin de mes'}, llegas a tiempo (${date}).`,
    keepsPeriods: 'Los gastos ya registrados conservan su quincena.',
    saved: 'Tarjeta guardada',
    nameTaken: 'Ya tienes una tarjeta con ese nombre',
    archive: 'Archivar tarjeta',
    archiving: 'Archivando…',
    archived: 'Tarjeta archivada',
    reactivate: 'Reactivar tarjeta',
    reactivating: 'Reactivando…',
    reactivated: 'Tarjeta reactivada',
    inUseTitle: 'No se puede archivar',
    inUseMessage: (name: string, items: string) =>
      `${name} todavía tiene: ${items}. Termínalos o cámbialos de tarjeta antes de archivarla.`,
    delete: 'Eliminar tarjeta',
    deleteConfirm: (name: string) => `¿Eliminar «${name}»?`,
    deleteMessage: 'Solo para una tarjeta agregada por error. No se puede deshacer.',
    deleting: 'Eliminando…',
    deleted: 'Tarjeta eliminada',
    hasHistoryTitle: 'No se puede eliminar',
    hasHistoryMessage: 'Esta tarjeta ya tiene movimientos registrados. Archívala en su lugar.',
    notFound: 'Esta tarjeta ya no existe.',
  },

  account: {
    title: 'Mi cuenta',
    logOut: 'Cerrar sesión',
    loggingOut: 'Cerrando sesión…',
    logOutConfirm: '¿Cerrar sesión en este dispositivo?',
    changeName: 'Cambiar nombre',
    name: 'Nombre',
    nameSaved: 'Nombre guardado',
    passkeys: {
      title: 'Llaves de acceso',
      caption:
        'Entras con Face ID o Touch ID, sin contraseña. Puedes tener una en cada dispositivo.',
      // A passkey without a device label (the browser didn't tell us the device).
      unnamed: 'Llave de acceso',
      thisDevice: 'Este dispositivo',
      added: (date: string) => `Agregada ${date}`,
      used: (when: string) => `usada ${when}`,
      add: 'Agregar llave de acceso en este dispositivo',
      adding: 'Agregando llave de acceso…',
      addedToast: 'Llave de acceso agregada',
      alreadyOnDevice: 'Este dispositivo ya tiene una de tus llaves de acceso.',
      addFailed: 'No se pudo agregar la llave de acceso. Intenta de nuevo.',
      renamed: 'Llave de acceso guardada',
      delete: 'Eliminar llave de acceso',
      deleteConfirm: (name: string) => `¿Eliminar «${name}»?`,
      deleteMessage: 'Ya no podrás entrar con ella. Puedes volver a agregarla después.',
      deleting: 'Eliminando…',
      deleted: 'Llave de acceso eliminada',
      lastTitle: 'No se puede eliminar',
      lastMessage: 'Necesitas al menos una llave de acceso para entrar.',
    },
    recovery: {
      title: 'Recuperación',
      caption: 'Úsalos si pierdes todos tus dispositivos.',
      row: 'Códigos de recuperación',
      available: (n: number) => `${n} de 10 disponibles`,
      explanation:
        'Si pierdes todos tus dispositivos, entras con uno de estos códigos y registras una llave de acceso nueva. Cada código sirve una sola vez. Si los perdiste o crees que alguien más los vio, genera códigos nuevos.',
      generate: 'Generar códigos nuevos',
      generateConfirm: '¿Generar códigos nuevos?',
      generateMessage: 'Los códigos anteriores dejarán de funcionar.',
      generateAction: 'Generar',
      generating: 'Generando códigos…',
    },
    household: {
      title: (name: string) => `Hogar · ${name}`,
      titleLoading: 'Hogar',
      you: 'Tú',
      invitePending: (date: string) => `Invitación pendiente · vence el ${date}`,
      inviteExpired: 'Invitación vencida',
    },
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
