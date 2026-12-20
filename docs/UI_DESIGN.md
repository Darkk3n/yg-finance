# UI Design — yg-finance ("Finanzas YG")

> Source of truth for the UI, the same way `DATA_MODEL.md` is for data. Written during build step 1d; must be approved by the user before step 1c (frontend code) begins. Mockups live in the "Finanzas YG — Visual direction" design canvas (claude.ai artifact); decisions are recorded here, not there.

**Status:** approved by the user on 2026-12-10 (§1–§4 also by both users). Step 1d is complete. The design can still change after real use: update this document and the canvas when it does.

## 1. Visual direction

**Decided**
- **Style: "Híbrido"** (option C of the visual-direction canvas). iOS-native chrome (large titles, rounded grouped cards, bottom tab bar, system font) with **dense, spreadsheet-like tables inside** the cards (compact rows, tabular figures, section headers with subtotals). The full forecast grid screen uses the density of option B inside this styling.
- **Theme:** light and dark, **following the system setting** (`prefers-color-scheme`). No manual toggle in v1.
- **Accent:** indigo (`#4F46E5` light / `#8B87FF` dark).
- **Font:** the system font stack (`-apple-system, "SF Pro Text", system-ui, sans-serif`); no web fonts. All amounts use `font-variant-numeric: tabular-nums` so columns align.

- Confirmed after a second look: C is final. Options A (iOS nativo) and B (Denso tipo hoja) stay on the canvas only as a record of what was compared.

**Design tokens: approved** (canvas page "Sistema visual (C)")

Colors (Tailwind v4 theme variables; dark mode overrides the same variables under `prefers-color-scheme: dark`). Contrast is measured against `surface`; every text color passes 4.5:1.

| Token (`--color-*`) | Use | Light | Dark |
|---|---|---|---|
| `canvas` | Screen background | `#F2F2F7` | `#000000` |
| `surface` | Cards and lists | `#FFFFFF` | `#1C1C1E` |
| `surface-2` | Section headers in tables; raised surfaces in dark | `#F2F2F7` | `#2C2C2E` |
| `line` | Separators | `#C6C6C8` | `#38383A` |
| `tabbar` | Tab bar (with backdrop blur) | `#F9F9F9` | `#121212` |
| `ink` | Primary text, outflows, balance | `#000000` | `#FFFFFF` |
| `ink-muted` | Secondary text, dates, card names | `#6C6C70` | `#AEAEB2` |
| `accent` | Buttons, links, active tab | `#4F46E5` | `#8B87FF` |
| `on-accent` | Text/icons on accent | `#FFFFFF` | `#0B0A1F` |
| `income` | Income | `#1E7B34` | `#30D158` |
| `negative` | Negative balance, errors | `#C4001A` | `#FF6961` |
| `warning` | Warnings, budget nearly used up | `#A15C00` | `#FFB340` |

- Outflows and balances use `ink`, not red. Red is reserved for negative balances and errors and always comes with a `−` sign, so meaning never depends on color alone.

Type scale (`--text-*`, size / line height / weight): `display` 32/38 bold (highlighted balance), `title-lg` 28/34 bold (screen title), `title` 17/22 semibold (section titles), `body-lg` 17/22 (form inputs: ≥16 px prevents iOS zoom on focus), `body` 15/20 (list rows, amounts), `table` 13/18 (dense tables, subtitles), `caption` 12/16 (metadata), `tab` 10/12 medium (tab labels).

Spacing: Tailwind's default scale (1 unit = 4 px). Screen margins and card padding 16 px; minimum tap target 44 px.

Radius: `control` 10 px (buttons, inputs), `card` 12 px, `sheet` 16 px (top corners of bottom sheets), `full` (chips, badges).

Shadows: cards have none (separated from the background by color). Sheets, menus and toasts use `shadow-float` (`0 8px 24px rgb(0 0 0 / 0.12)`); in dark mode no shadow: the dimmed backdrop separates them, and grouped fields inside a sheet use `surface-2`.

Icons: outline style, 1.8 px stroke, round caps, `currentColor`; 24 px in the tab bar, 20 px inline. Library chosen in §10.

## 2. Platforms and layout

**Usage:** mostly phone (both users, iPhone PWA). Desktop is used mainly to review the forecast grid on a bigger screen, so desktop design effort goes there; other screens only need to work well on desktop, not be redesigned for it.

**Breakpoints** (by width, not device; Tailwind v4 custom breakpoint `--breakpoint-tablet: 600px` plus the default `lg`)
- **Base (< 600 px): the primary design**, drawn at 390 px wide (iPhone). Also iPad Split View / Slide Over.
- **`tablet` (600–1023 px), e.g. iPad mini portrait (744 px):** the phone layout with the bottom tab bar, but content in a centered column (max 640 px); forms open as a **centered modal ~540 px wide** (iPadOS form-sheet style) instead of a bottom sheet; Pronóstico opens in **grid view** (about 4 quincenas visible). Mockup: canvas page "Pantallas: Pronóstico", "Pronóstico — iPad mini vertical".
- **`lg` (≥ 1024 px), desktop and iPad mini landscape (1133 px):** the bottom tab bar becomes a left sidebar (~220 px) with the same destinations. Content sits in a centered column (max ~720 px). **Exception: the forecast grid uses the full width** (more periods visible at once, sticky first column kept). Forms open as a centered modal (same component as the sheet, different container).

**Devices:** iPhone (main, expense entry), computer (forecast review), **iPad mini 8.3"** (a third device, both orientations). Every layout must therefore work with **touch and with a mouse**:
- Nothing depends on hover alone: hover highlights are an extra for mice; on touch, tapping a grid cell highlights its row and column.
- Tap targets ≥ 44 px at every width; swipe-to-delete also works on `lg` touch screens, and every swipe action also exists in the edit sheet.
- Modals scroll so the focused field stays visible above the on-screen keyboard (iPad).

**iPhone PWA (standalone)**
- Manifest `display: standalone`; viewport `width=device-width, initial-scale=1, viewport-fit=cover`.
- Safe areas: padding via `env(safe-area-inset-*)`; large titles clear the notch/Dynamic Island, the tab bar sits above the home indicator (its height includes `safe-area-inset-bottom`).
- Status bar: `apple-mobile-web-app-status-bar-style: default`, so it follows light/dark with the system.
- `theme-color`: two `<meta>` tags with `media="(prefers-color-scheme: …)"`, set to `canvas` (`#F2F2F7` light, `#000000` dark).
- **No pull-to-refresh in v1** (iOS standalone has none, and we don't build a custom one). Data is refetched when the app returns to the foreground and when a screen is opened.
- No double-tap zoom or long-press callout on app chrome (`touch-action: manipulation`, `-webkit-touch-callout: none` on controls). Pinch zoom stays enabled for accessibility.

**App icon and splash**
- Icon: **variant B "Sólida"** (canvas page "Ícono"): indigo background (`#4F46E5`), solid white wallet with a light-indigo card (`#A5A1FF`) peeking out the top, and "YG" in indigo, heavy weight, centered on the wallet. The "YG" letters are converted to outlined paths in the final SVG (no dependency on the device font).
- Files: `apple-touch-icon` 180×180 (no transparency, square corners: iOS applies the mask), manifest icons 192 and 512, plus a 512 `maskable` version with the glyph inside the central 80% safe zone; `favicon.svg` for desktop browsers.
- **No iOS splash images** (they need one image per device size). iOS shows a plain screen in the manifest `background_color` (`canvas`) during the short launch.

## 3. Information architecture and navigation

**Navigation pattern**
- **Phone and `tablet` width:** bottom tab bar with five items: **Inicio · Gastos · ＋ · Pronóstico · Más**. The center **＋** is a prominent button (accent-filled circle) that opens the "Nuevo gasto" sheet from any screen; it is an action, not a destination.
- **Desktop (`lg`):** the same items in a left sidebar; **＋** becomes a "Nuevo gasto" accent button at the top of the sidebar.
- Tab bar is hidden on full-screen flows (auth, onboarding) and while a sheet is open.

**Inicio (home): a summary**, not a list or the grid.
- Current quincena for the signed-in user: income, outflow, balance (balance in `display` size).
- Preview of the next quincena (balance, with a link to Pronóstico).
- Latest expenses (a few rows, link to Gastos).
- Budget warnings, once budgets exist (step 7).
- Exact layout is defined in §4.

**Gastos:** one tab with a segmented control at the top: **"Tarjetas" | "Efectivo / débito"** (the two groups of DATA_MODEL §5.0).
- Tarjetas: card expenses, grouped by card.
- Efectivo / débito: cash/debit expenses, listed by day.
- The selected segment is kept in the URL so back/reload return to it.

**Pronóstico:** the forecast grid (DATA_MODEL §6.5), full width on desktop.

**Más:** a grouped iOS-style list:
- *Planeación:* Ingresos, Gastos fijos (recurring expenses), Meses sin intereses (installment plans), Presupuestos, Gasolina.
- *Configuración:* Tarjetas (payment methods), Categorías.
- *Cuenta:* Mi cuenta (name, passkeys, recovery codes, and the Hogar section: household name and members), Cerrar sesión.
- Budgets and Fuel are listed only once built (steps 7–8).

**Screen list and routes** (paths in English, per the language rules; titles in Spanish)

| Route | Screen (UI title) |
|---|---|
| `/` | Inicio |
| `/expenses?group=cards` / `?group=cash` | Gastos (Tarjetas / Efectivo / débito) |
| `/expenses/new` | Nuevo gasto (sheet over the current screen; direct URL opens it over Gastos) |
| `/expenses/:id` | Detalle / editar gasto |
| `/forecast` | Pronóstico |
| `/more` | Más |
| `/incomes`, `/incomes/new`, `/incomes/:id` | Ingresos |
| `/recurring`, `/recurring/new`, `/recurring/:id` | Gastos fijos |
| `/installments`, `/installments/new`, `/installments/:id` | Meses sin intereses |
| `/budgets` | Presupuestos (step 7) |
| `/fuel` | Gasolina (step 8) |
| `/payment-methods`, `/payment-methods/new`, `/payment-methods/:id` | Tarjetas |
| `/categories` | Categorías |
| `/account` | Mi cuenta (passkeys, recovery codes, Hogar section) |
| `/login` | Iniciar sesión |
| `/invite/:token` | Aceptar invitación (registration with passkey) |
| `/recover` | Recuperar acceso (recovery code) |

**Back behavior**
- Tab roots (`/`, `/expenses`, `/forecast`, `/more`) have no back button; switching tabs does not stack history (each tab remembers its scroll position).
- Pushed screens (from Más, or a detail) show an iOS-style back button with the previous screen's title in the header; on iPhone the edge-swipe back gesture of standalone mode is not available, so the button is always present.
- Sheets close with "Cancelar", a swipe down, or the browser back (opening a sheet pushes a history entry, so back closes it instead of leaving the screen).
- After saving a form, return to where it was opened from.

**Deep links**
- Every screen above is reachable by URL (useful on desktop and for bookmarks); unauthenticated access redirects to `/login?next=<path>` and returns there after login.
- The invite link (`/invite/:token`) is the only link meant to be shared.

## 4. Screens

Mockups: canvas pages "Pantallas: Inicio y Nuevo gasto", "Pantallas: Gastos", "Pantallas: Pronóstico", "Pantallas: Ingresos y Gastos fijos", "Pantallas: Meses sin intereses", "Pantallas: Tarjetas", "Pantallas: Más y Categorías", "Pantallas: Mi cuenta", "Pantallas: Acceso" and "Pantallas: Presupuestos y Gasolina" (sample data). All §4 screens are defined.

### 4.1 Inicio

Shows **the signed-in user's share only** (per-person rules of DATA_MODEL §6.3: shared items count at 50%). No household-total view in v1.

Layout, top to bottom:
1. **Header:** caption with the current quincena range ("Quincena del 1 al 15 de diciembre") over the large title "Inicio".
2. **Quincena card:** "Te queda esta quincena" with the balance in `display` size (red with `−` if negative); a caption with the days left until payday ("Faltan 9 días para el 15 dic"); below a separator, Ingreso (in `income` color) and Gastos side by side.
3. **Siguiente quincena row:** label, date range and the next quincena's balance; the whole row opens Pronóstico.

**Without income** (the signed-in user has no `incomes` rows; income is optional per person, DATA_MODEL §9): items 2 and 3 change, the rest stays.
- **Quincena card:** "Tus gastos esta quincena" with the user's share of outflows in `display` size (`ink`, never red: it is not a balance); the same days-to-payday caption; below the separator, **Tarjetas** and **Efectivo / débito** side by side instead of Ingreso and Gastos.
- **Siguiente quincena row:** the next quincena's outflows instead of its balance ("Gastos" under the amount).
- Nothing to switch on: adding a first income turns the card into the balance version, deleting the last one turns it back. No setting, no user-specific code.
4. **Budget warnings** (from step 7): one row per category at ≥ 90% of its budget, in `warning` color; opens Presupuestos. Hidden when there are none or budgets aren't built yet.
5. **Últimos gastos:** the 5 most recent expenses (any group, by `spent_on` then `created_at`), "Ver todos" opens Gastos. Two-line rows, **plain text, no category icons:** description (truncated with ellipsis) plus an "Ambos" badge if shared; second line "<card or Efectivo / débito> · <date>" ("Hoy", "Ayer", else "5 dic"); amount right-aligned. Tapping a row opens the expense detail.

States:
- **First use** (the household has no payment methods yet): the quincena card and next-quincena row are replaced by a **"Configura tu quincena" checklist**: Agrega tus tarjetas → ingresos (labelled "opcional") → gastos fijos → meses sin intereses; each row opens that screen, done steps show a check and strike-through. The income step is checked when the signed-in user has an income. The checklist disappears once there are cards; income is never required.
- **No expenses:** Últimos gastos shows "Aún no hay gastos. Toca ＋ para registrar el primero."
- **Loading:** skeleton blocks with the same shapes as the cards and rows (no spinner over the whole screen).
- **Error:** the affected card shows "No se pudo cargar" with a "Reintentar" button; the rest of the screen stays usable.

### 4.2 Nuevo gasto

Opens as a **bottom sheet at almost full height** from the ＋ tab (centered modal from the `tablet` width up, §2). Title "Nuevo gasto", "Cancelar" at the top left; dismissing with typed data asks "¿Descartar este gasto?" first.

Flow and fields, in order:
1. **Monto:** large centered input, focused on open with the decimal keypad (`inputmode="decimal"`). Required, > 0, two decimals max; formatted as MXN on blur.
2. **Descripción:** text, required. **Recent descriptions** appear as chips (most recently used first, up to ~8, horizontal scroll), labeled "Recientes (opcional)". Tapping one fills the description **plus category, payment method and "para quién"** from the last expense with that description. **It never fills the amount** (option A). Typing by hand works the same; the chips are hidden when there is no history.
3. **Categoría:** row that opens a picker; defaults to empty ("Sin categoría" allowed, matching the nullable column).
4. **Fecha:** defaults to today ("Hoy, 6 dic"); opens a date picker.
5. **Pago:** chips, "Efectivo / débito" first, then active cards ordered by `pay_half` then name. Required (one is always selected; default "Efectivo / débito").
6. **Para quién:** segmented control **Yo · Ambos · <other person's display name>**. Default "Yo". Shared ("Ambos") is in practice only used with cards; cash/debit expenses are personal. Not enforced (no data-model rule): "Ambos" stays available for cash/debit, but the default is always "Yo".
7. **Quincena:** pre-filled by DATA_MODEL §6.1 (card cut-off day + the card's quincena) and recalculated when the date or payment method changes (until the user sets it by hand). Shown as the payday ("15 ene"), with a caption explaining why: for cards "BBVA G corta el día 5: este gasto se paga el 15 ene."; for cash/debit "Cuenta en la quincena en que lo gastaste."
8. **Notas:** optional, collapsed behind an "Agregar" row.
9. **Guardar:** full-width primary button at the bottom (thumb reach).

A repeat expense is about **4 taps plus typing the amount**: ＋ → amount → recent chip → Guardar.

States:
- **Saving:** the button shows a spinner and "Guardando…"; the form is disabled.
- **Success:** the sheet closes and a toast says "Gasto guardado". The screen underneath refreshes.
- **Validation errors:** inline under the field, in Spanish, shown on save attempt (not while typing).
- **API error:** the sheet stays open with the data intact; toast with the mapped Spanish message (§5) and the button re-enabled.

**To validate in step 5:** the user originally pictured this as fully manual entry. Recents (option A) is the starting point, but try it in the real app; if it doesn't feel right, drop the chips and nothing else changes. Alternative kept in mind: a grey hint with the last amount in the amount field (option C).

### 4.3 Gastos

Tab root with the title "Gastos" and a segmented control **"Tarjetas" | "Efectivo / débito"** (kept in the URL, `?group=cards|cash`).

**Amounts in Gastos are full amounts**, as charged on the statement or paid in cash (a shared $689.26 shows as $689.26). Only Inicio and Pronóstico show the user's share. Both users see **all household expenses**; rows carry a tag when the expense is not the viewer's own: "Ambos" (shared, accent tint) or the other person's display name (neutral tint).

**Tarjetas segment:** one row per active card, not a flat list (each card's next payment falls in a different quincena, so a single period filter doesn't fit).
- Grouped by `pay_half`: "Se pagan el 15" and "Se pagan a fin de mes"; cards ordered by name inside each group.
- Each row: card name; "<n> gastos · pago <date>" for the card's **next payment** period; the total of its expenses in that period (semibold), or "—" with "Sin gastos"; chevron. Tapping opens the card detail (4.4).
- A caption under the control: "Lo registrado en cada tarjeta para su próximo pago. Fijos y meses sin intereses están en Pronóstico." (this list shows `expenses` only).
- Empty (no cards yet): "Aún no tienes tarjetas" with a button "Agregar tarjeta" (opens `/payment-methods/new`).

**Efectivo / débito segment:** a list by day for one quincena.
- Period switcher card: "‹ Quincena del 1 al 15 dic ›" (44 px arrow buttons); defaults to the current quincena.
- Summary card: "Gastado" total for the period; below it, one progress line per **set-aside fund** active in the period (e.g. "Fondo Comida y Despensa · $1,205.00 de $4,000.00"; DATA_MODEL §5.0). Bar in `accent`, turning `warning` from 90% and `negative` past 100%.
- Day groups, newest first: header "Hoy, 6 dic" / "Ayer, 5 dic" / "3 dic" with the day subtotal on the right; rows show description, "<category>" (plus " · del fondo" when the expense is covered by a fund and therefore not counted in the forecast), amount.
- Empty period: "Sin gastos en esta quincena."

**Both segments:** loading shows skeleton rows; errors show "No se pudo cargar" + "Reintentar" in place of the list. No search or person filter in v1 (**revisit after real use**: the user will say whether a "Todos · Míos" filter is needed).

**Swipe to delete** (any expense row, in both segments and in the card detail): swiping left reveals a red "Eliminar" action; tapping it (or a full swipe) **always opens a confirmation dialog** ("¿Eliminar «Sam's» por $689.26?" with "Eliminar" in red and "Cancelar"). Nothing is deleted without confirming. Tapping a row (without swiping) opens Editar gasto. Gesture details and motion go in §7.

### 4.4 Card detail

Pushed screen from Tarjetas (back button "‹ Gastos"; the tab bar stays visible).
- Large title with the card name; caption "<Tarjeta de crédito | Tarjeta departamental> · se paga el 15 de cada mes" (or "a fin de mes").
- Expenses grouped **by quincena**, newest first: header "<payday> · próximo pago" / "<payday> · pagado" with the period subtotal; rows show description, "<date> · <category>", tag (Ambos / other person), amount.
- Older periods load as the user scrolls.
- Empty: "Sin gastos registrados en esta tarjeta."
- Editing the card itself (name, pay half, days) lives in Más › Tarjetas, not here.

### 4.5 Editar gasto

The Nuevo gasto sheet (4.2) pre-filled, titled "Editar gasto".
- The quincena keeps its stored value; it is only recalculated if the user changes the date or payment method.
- Footer caption "Registrado por <ti | name> · <date, time>" (from `created_by_user_id` / `created_at`).
- Primary button "Guardar cambios"; below it a red text button **"Eliminar gasto"**, which opens the same confirmation dialog as the swipe.
- After deleting: the sheet closes and a toast says "Gasto eliminado". (No undo in v1.)
- Either user can edit or delete any household expense.

### 4.6 Pronóstico

The forecast grid of DATA_MODEL §6.5. Amounts are **the viewed person's share** (rows marked "Ambos" count at 50%); a caption says so ("Tu parte: lo marcado “Ambos” cuenta al 50%").

**Grid (desktop, and phone "Ver cuadrícula")**
- **Columns = quincenas**, two header rows: month ("Dic 2026") over the payday ("15", "31"). The current quincena column is tinted (`accent` at low opacity) and its header reads "15 · hoy" (just "15" on phone).
- **Rows, in order:** Ingreso (`income` color) → **Efectivo / débito** section (recurring expenses without a card, then "Contado") → **one section per card**, ordered by `pay_half` then name (recurring expenses, installment plans, then "Contado") → **Total gastos** → **Saldo** (bold; negative in `negative` color with `−`).
- **Section header rows** (`surface-2` background, semibold) show the section subtotal per quincena and a chevron; clicking/tapping collapses the section to that one row. Desktop starts with all sections expanded; "Contraer todo / Expandir todo" toggles them all.
- Sections with no rows in the range are not shown (e.g. a card with nothing charged).
- **Installment cells:** amount with `n/total` below in `caption` size, muted. After the last installment the cells are empty. In the month a plan was paid off early, the cell shows the payoff amount with "liquidado" below instead of `n/total`; later cells are empty (DATA_MODEL §6.2). The "Liquidar" flow is in 4.9.
- **Shared rows:** "Ambos" badge next to the name.
- **"Contado"** (the sheet's word, kept on purpose): sum of the logged `expenses` of that group per quincena, excluding covered cash/debit expenses. Collapsed by default; expanding it adds one muted, indented row per expense ("Cinépolis · 3 dic") with its amount in its quincena column.
- **Cells:** see §6 (no `$`, empty instead of 0, tabular figures, right-aligned).
- **Sticky:** first column sticky on horizontal scroll; header rows sticky on vertical scroll; on desktop the Total gastos and Saldo rows (just Total gastos without income) are sticky at the bottom of the grid area so the total is always visible.
- **Tapping/clicking a cell:** on a recurring or installment row opens that item's edit screen; on "Contado" toggles its detail; on an expense detail row opens Editar gasto. Desktop highlights the hovered row and column.
- **Range:** starts at the **current month** (no past quincenas by default) and runs to the end month of DATA_MODEL §6.5 (the last installment, but at least 6 months ahead). A range button ("Dic 2026 – Jun 2027") lets the user change start and end months (including past ones). A **"Hoy"** button scrolls back to the current quincena.
- **Person switch:** segmented control **Yo | <other person's display name>**, default "Yo" (either user can view the other's forecast, DATA_MODEL §9). If the viewed person has no incomes, the grid is **expenses only**: no Ingreso and no Saldo rows, Total gastos is the last row, and the caption adds "Sin ingresos registrados: solo se muestran gastos." (no negative "balance" that means nothing).

**Desktop:** full content width (exception to the 720 px column, §2). Toolbar: title + caption on the left; person switch, range, "Contraer todo" and "Hoy" on the right.

**Phone and `tablet` width:** two views of the same data, with a toggle in the header ("Ver cuadrícula" / "Ver quincena"); the choice is remembered on the device. The phone starts in the quincena view; the `tablet` width (iPad mini portrait) starts in the grid, with the desktop toolbar wrapping onto a second row and sections expanded.
- **Default: one quincena at a time.** Period switcher "‹ Quincena del 16 al 31 dic ›" (starts at the current quincena); a summary card with **Saldo** in large type (red if negative) and Ingreso / Gastos below (without income: **Gastos** in large type, `ink`, with Tarjetas / Efectivo / débito below); then one grouped list per section (only sections with charges in that quincena), the section subtotal in its header, rows with name, `n/total` and "Ambos" where they apply, amount on the right. "Contado" rows expand to their expenses.
- **Grid:** the grid above in a horizontally scrolling card (about 3 quincenas visible); sections start collapsed on phone.
- The phone is mainly for entering expenses; the full review happens on desktop.

States: loading shows a skeleton grid (header + grey bars); error shows "No se pudo cargar el pronóstico" + "Reintentar"; no data at all (no cards or recurring expenses) shows the same "Configura tu quincena" checklist as Inicio.

### 4.7 Ingresos

Mockups: canvas page "Pantallas: Ingresos y Gastos fijos".

**List** (`/incomes`, pushed from Más; back button "‹ Más", **＋** at the top right opens Nuevo ingreso).
- Caption: "Cada ingreso cuenta en el Pronóstico de quien lo recibe. Es opcional: sin ingresos, Inicio y Pronóstico muestran solo gastos."
- Grouped by who receives it (`user_id`): "Tuyos" first, then the other person's display name.
- Rows: name; "<frecuencia> · desde <mes>" (plus " · hasta <mes>" when it has an end, or the single date for "Una vez": "Una sola vez · 15 dic 2026"); amount right-aligned with "por quincena" / "por mes" under it (nothing for "Una vez").
- Only items active now or in the future are listed. Ended ones go in a collapsed **"Terminados (n)"** row at the bottom. Rows superseded by an amount change are not listed: they show in the item's Historial.
- A person with no incomes: their group shows "Sin ingresos registrados" with the caption "Su Pronóstico muestra solo sus gastos."
- Empty (no incomes at all): "Aún no hay ingresos" with an "Agregar ingreso" button.

**Form** (sheet, same container as Nuevo gasto; `/incomes/new`, `/incomes/:id`):
1. **Monto** (large input, decimal keypad), per occurrence.
2. **Nombre** (required).
3. **Lo recibe:** segmented **Yo · <other person>**, default Yo. No "Ambos" (an income always belongs to one person).
4. **Frecuencia:** segmented **Cada quincena · Mensual · Una vez** (enum labels: `every_pay_period`, `monthly`, `one_time`).
5. **Se recibe el:** segmented **15 · Fin de mes** (`pay_half`); shown only for Mensual and Una vez.
6. **Desde** (month) and **Hasta** (month, optional: empty shows "Sin fin" and the income repeats indefinitely). For Una vez there is a single **Mes** row instead.
7. **Notas** (collapsed behind "Agregar").
8. Guardar / Guardar cambios; in edit mode a red **"Eliminar ingreso"** (confirmation dialog). To stop an income, set Hasta; deleting is for entries made by mistake and the dialog says it also disappears from past quincenas.

**Changing an amount** (shared with Gastos fijos, DATA_MODEL §5 validation rules): when the amount of an existing item changes, Guardar opens a dialog **"¿Cambió el monto?"** ("De $18,500.00 a $19,500.00. El monto anterior queda en el historial y el Pronóstico usa el nuevo desde el mes que elijas."):
- **"A partir de <mes>"** row (defaults to next month) + primary button **"Cambiar desde <mes>"**: sets `end_month` on the old row to the month before and creates a new row with `replaces_id`.
- **"Corregir: era un error de captura":** updates the amount in place.
- **Cancelar:** back to the form, nothing saved.
- Changing other fields (name, notes, Hasta) saves directly without the dialog.
- The edit form shows a **Historial** section (only when there are earlier rows): one line per previous amount with its month range.

**Usage note: food vouchers** ("vales de despensa"): entered as a Mensual income; the groceries bought with them and with cash are logged as Efectivo / débito in Supermercado and covered by the "Comida y Despensa" set-aside fund (4.8), sized for the total grocery spend. No separate payment method for vouchers.

### 4.8 Gastos fijos

**List** (`/recurring`, pushed from Más; same header as 4.7, ＋ opens Nuevo gasto fijo).
- Caption: "Se suman solos en el Pronóstico, quincena tras quincena."
- Grouped like the Pronóstico: **Efectivo / débito** first, then one group per card ordered by `pay_half` then name, headed "<card> · se paga el 15" / "a fin de mes".
- Rows: name with tags ("Ambos" accent tint, the other person's name neutral, **"Fondo"** neutral for set-aside funds); second line "<frecuencia>" plus " · el 15 / fin de mes" for Efectivo / débito monthly items, " · cubre <categoría>" for funds, " · hasta <mes>" when it ends; amount right-aligned.
- "Terminados (n)" and Historial work as in 4.7. Empty: "Aún no hay gastos fijos" + "Agregar gasto fijo".

**Form** (sheet; `/recurring/new`, `/recurring/:id`):
1. **Monto**, **Nombre**, **Categoría** (optional).
2. **Pago:** chips "Efectivo / débito" + active cards (same as Nuevo gasto). Default Efectivo / débito.
3. **Para quién:** **Yo · Ambos · <other person>**, default Yo.
4. **Frecuencia:**
   - **With a card: Mensual · Una vez only** ("Cada quincena" is hidden: a card is paid once a month). No quincena control; a caption says "Se cobra con <card>: el 15" (the card's `pay_half`, stored in `pay_half` at creation). Switching from Efectivo / débito with "Cada quincena" selected to a card changes it to Mensual.
   - **With Efectivo / débito:** Cada quincena · Mensual · Una vez; **"Se paga el" 15 · Fin de mes** shown for Mensual and Una vez.
5. **Desde / Hasta** (Hasta optional, "Sin fin"); Una vez uses a single Mes row.
6. **"Es un fondo apartado"** switch, **only with Efectivo / débito**. On: a required **"Cubre"** category picker (`covers_category_id`) and the caption "Tus gastos de <categoría> en efectivo / débito salen de este fondo: se registran, pero no se suman otra vez al Pronóstico." Switching the payment to a card turns it off.
7. **Notas**; Guardar; in edit mode "Eliminar gasto fijo" (confirmation) and the "¿Cambió el monto?" dialog of 4.7.

### 4.9 Meses sin intereses

Mockups: canvas page "Pantallas: Meses sin intereses". One plan is called a **"compra a meses"** in the UI.

**List** (`/installments`, pushed from Más; back "‹ Más", ＋ opens Nueva compra a meses).
- Caption: "Cada mensualidad se suma sola en el Pronóstico hasta terminar."
- **Summary card** at the top: **"Por pagar"** in large type (Σ `remaining_amount` of active plans, DATA_MODEL §6.4); below a separator, **"Al mes"** (Σ installment amounts of plans charging this month) and **"Planes activos"** (count). Gives the payoff-planning figure (the sheet's "Para liquidar" column) at a glance.
- Grouped by card, ordered by `pay_half` then name, header "<card> · se paga el 15 / a fin de mes" with "<total> al mes" on the right.
- Rows: name + tags (Ambos / other person, as in 4.8); second line "<n> de <total> · hasta <last month>" (a plan that hasn't started yet: "Empieza <mes> · 0 de <total>"); right side the installment amount with "restan <remaining_amount>" under it; a 4 px progress bar (`accent` on a neutral track) across the bottom of the row.
- **Amounts are full amounts** (as charged on the card), like Gastos; the 50% share only applies in Inicio and Pronóstico.
- Plans whose last charge (or payoff month) has been paid move to a collapsed **"Terminados y liquidados (n)"** row; rows there read "Terminado · <last month>" or "Liquidado · <month> · <amount>".
- Empty: "Aún no hay compras a meses" + "Agregar compra a meses". Loading / error as in 4.3.

**Form** (sheet; `/installments/new`, `/installments/:id`), title "Nueva compra a meses" / "Editar compra a meses":
1. **Monto total de la compra** (large input, decimal keypad).
2. **Nombre** (required), **Categoría** (optional).
3. **Tarjeta:** chips with active cards only (no Efectivo / débito: a plan always needs a card). Required; no default when there is more than one card.
4. **Para quién:** Yo · Ambos · <other person>, default Yo.
5. **Meses:** segmented **3 · 6 · 9 · 12 · 18 · 24 · Otro** ("Otro" shows a number input).
6. **Mensualidad:** pre-filled with total ÷ months rounded to cents and recalculated when either changes, until the user edits it by hand (banks round differently; DATA_MODEL allows the mismatch).
7. **Primer cargo** (month): defaults to the card's next payment month (DATA_MODEL §6.1 with today's date); may be in the past, for plans already running.
8. Live caption: "Se cobra <el 15 / a fin de mes> con <card>. Último cargo: <mes>." plus, when the first charge is in the past, "Ya van <n> de <total> pagadas." So a plan copied from the sheet can be checked against it.
9. **Notas**; Guardar.

Edit mode adds, above the form:
- A **progress card:** "Pagadas <n> de <total>" with "hasta <mes>" and a 6 px bar; "Restan <k> mensualidades" with `remaining_amount`; caption "Siguiente cargo: <amount> el <payday>, con <card>."
- A **"Liquidar…"** button (accent tint, full width).
- Below the form: "Registrado por <ti | name> · <date, time>", "Guardar cambios" and a red **"Eliminar compra a meses"** (confirmation dialog saying it also disappears from past quincenas; for plans entered by mistake: a finished or paid-off plan is kept, not deleted).
- Changing amounts, months or first charge updates the plan in place (a plan is a fixed contract; no "¿Cambió el monto?" dialog).

**Liquidar** (second sheet over the edit sheet), title "Liquidar <name>":
- **Monto para liquidar** (large input): pre-filled with `remaining_amount` (counting the payoff month's installment as not yet paid, DATA_MODEL §6.4); caption "Calculado: <k> mensualidades de <amount>. Si <card> te da otro monto, escríbelo." There is no separate field to store a bank quote ahead of time: the amount is entered here when paying.
- **Se paga en** (month): defaults to the next charge month; limited to the plan's range.
- **"Así queda en el Pronóstico":** row "<payday>" with the payoff amount and "en lugar de la mensualidad de <amount>"; row "<next month> – <last month>" with "Ya no se cobra" and "<n> mensualidades menos".
- **Liquidar** (primary) saves `paid_off_month` + `payoff_amount_override`; the sheets close back to the list and a toast says "Compra liquidada".
- A paid-off plan's edit sheet replaces the progress card with "Liquidado en <mes> · <amount>" and a **"Deshacer liquidación"** text button (clears `paid_off_month`, after a confirmation).

### 4.10 Tarjetas

Mockups: canvas page "Pantallas: Tarjetas". Payment methods are called **tarjetas** in the UI (cash/debit is not one, DATA_MODEL §5.0).

**List** (`/payment-methods`, pushed from Más › Configuración; back "‹ Más", ＋ opens Nueva tarjeta).
- Caption: "Cada tarjeta se paga siempre en la misma quincena."
- Grouped like Gastos: **"Se pagan el 15"** and **"Se pagan a fin de mes"**, cards ordered by name.
- Rows: card name; second line "<Crédito | Departamental> · corta el <d> · límite el <d>"; chevron opens the edit sheet.
- Archived cards (`is_active = false`) go in a collapsed **"Archivadas (n)"** row at the bottom; opening one shows its form with "Reactivar tarjeta" instead of "Archivar tarjeta".
- Empty: "Aún no tienes tarjetas" + "Agregar tarjeta" (the first step of Inicio's "Configura tu quincena" checklist).

**Form** (sheet; `/payment-methods/new`, `/payment-methods/:id`), title "Nueva tarjeta" / "Editar tarjeta":
1. **Nombre** (required, unique in the household: API code `payment_method_name_taken` → "Ya tienes una tarjeta con ese nombre").
2. **Tipo:** segmented **Crédito · Departamental** (`credit_card`, `store_card`). A label only; it changes no behavior.
3. **Se paga:** segmented **El 15 · A fin de mes** (`pay_half`). No default on a new card: the user must pick one.
4. **Día de corte** and **Fecha límite de pago** (`statement_cut_day`, `due_day`): both required, picked from 1–31. Caption: "Vienen en tu estado de cuenta. Una compra hecha el día de corte ya pasa al siguiente." Days past the end of a short month mean its last day (DATA_MODEL §6.1).
5. **"Así se pagan tus compras":** a live preview of the next two statements from today, recalculated on every change (DATA_MODEL §6.1). Each row: "Del 5 nov al 4 dic" with "se pagan el 15 dic · vence el 24 dic". Shown once the quincena and both days are set.
6. **Late-payment warning:** when the payday falls after the due date (DATA_MODEL §6.1 late-payment check), the preview rows turn `warning` color and a warning box appears: **"Pagarías tarde"** + "El estado de cuenta que corta el 20 dic vence el 5 ene, pero lo pagarías hasta el 15 ene." When the other quincena would be on time it adds "Si se paga <a fin de mes | el 15>, llegas a tiempo (<date>)." It is a warning only: Guardar stays enabled.
7. Guardar / **Guardar cambios**. In edit mode a caption under the button: "Los gastos ya registrados conservan su quincena." (changing the cut-off or quincena only affects new expenses; stored `period_month`/`period_half` are not recalculated).

**Archive instead of delete**
- Edit mode shows **"Archivar tarjeta"** (accent text button, not red: it is reversible). Archiving hides the card from the Pago / Tarjeta chips and from Gastos › Tarjetas; its past expenses, card detail and Pronóstico history stay.
- **Archiving is blocked while the card still charges something:** active or future compras a meses or gastos fijos. The dialog lists them ("Sears todavía tiene: Refrigerador (4 de 12), Seguro (mensual). Termínalos o cámbialos de tarjeta antes de archivarla.") with only an "Entendido" button. API code `payment_method_in_use`.
- **"Eliminar tarjeta"** (red, with confirmation) appears only for a card with no expenses, plans or recurring items ever recorded (a card added by mistake).

### 4.11 Más

Mockups: canvas page "Pantallas: Más y Categorías". Tab root (`/more`), large title "Más", no back button.
- Grouped list as in §3: **Planeación** (Ingresos, Gastos fijos, Meses sin intereses, Presupuestos, Gasolina), **Configuración** (Tarjetas, Categorías), **Cuenta** (Mi cuenta; Hogar is a section inside it, 4.13). Presupuestos and Gasolina appear once built (steps 7–8).
- Each row: a 20 px outline icon in `accent` (trend line, repeat arrows, calendar, pie, fuel pump, card, tag, person, house), the label, a muted **count** on the right where it helps (active incomes, active recurring expenses, active plans, active cards, categories), chevron.
- **"Cerrar sesión"**: a separate card with a centered red button; asks "¿Cerrar sesión en este dispositivo?" before signing out, then goes to `/login`.
- Footer caption "Finanzas YG · versión <version>".
- Counts load with the rest of the screen; on error they are just omitted (the rows still work).

### 4.12 Categorías

**List** (`/categories`, pushed from Más; back "‹ Más"; header right: **"Editar"** and ＋).
- Caption: "Toca una para cambiarle el nombre."
- One card with all categories in `sort_order` (the household's shared order, also used by every category picker). Plain text, **no icons in v1** (the `icon` column was dropped from DATA_MODEL).
- A category covered by a set-aside fund shows a second line "La cubre el fondo <fondo>".
- Empty (only if every category was deleted): "Aún no hay categorías" + "Agregar categoría".

**Add / rename** (no separate form): ＋ or tapping a row opens a small dialog, **"Nueva categoría"** / **"Cambiar nombre"**, with one text field (pre-filled when renaming), "Cancelar" and "Guardar". Name required and unique in the household (API code `category_name_taken` → "Ya existe una categoría con ese nombre"). A new category goes to the end of the list. Renaming changes the name everywhere, past expenses included.

**Editar mode** (header shows **"Listo"** instead of Editar and ＋):
- Each row gets a red ⊖ button on the left and a drag handle on the right; dragging reorders (saved when tapping Listo); caption "Arrastra para cambiar el orden en que aparecen."
- ⊖ asks **"¿Eliminar «<name>»?"** ("Ya no aparecerá al registrar gastos. Los gastos que ya la tienen la conservan."). Deleting is a soft delete: the category leaves the pickers and this list, and existing expenses, plans and recurring items keep showing its name.
- **Blocked** while a set-aside fund covers it or a budget uses it: the dialog says which ("Supermercado la cubre el fondo Comida y Despensa. Cambia o termina el fondo antes de eliminarla.") with only "Entendido". API code `category_in_use`.

### 4.13 Mi cuenta (with Hogar)

Mockups: canvas page "Pantallas: Mi cuenta". Pushed from Más (`/account`; back "‹ Más"). **Hogar is a section of this screen**, not its own screen: `/household` and the Más row are dropped. Invites are created only by the seed/CLI script (DATA_MODEL §4), so the app has no invite UI.

1. **Profile card:** initial in an accent-tint circle, display name, email (muted), and a **"Cambiar nombre"** button that opens a one-field dialog. Each user can change only their own name. The email is not editable (it is the passkey user name).
2. **Llaves de acceso** (section title): "Entras con Face ID o Touch ID, sin contraseña. Puedes tener una en cada dispositivo."
   - One row per passkey: `device_label` (default from the browser/OS at registration, e.g. "iPhone"), "Agregada <date> · usada <hoy | hace n días | date>", and an **"Este dispositivo"** tag on the one used for the current session.
   - Tapping a row opens a small dialog: rename it or **"Eliminar llave de acceso"** (confirmation). Deleting the **last** passkey is blocked ("Necesitas al menos una llave de acceso para entrar."; API code `last_passkey`).
   - **"Agregar llave de acceso en este dispositivo"** (accent row) starts a WebAuthn registration for the signed-in user; toast "Llave de acceso agregada".
3. **Recuperación:** one row "Códigos de recuperación" with "<n> de 10 disponibles" (in `warning` color when 3 or fewer are left). It opens a screen with the same count, an explanation and **"Generar códigos nuevos"**, which asks for confirmation ("Los códigos anteriores dejarán de funcionar.") and a Face ID / passkey check, then shows the new codes (below).
4. **Hogar · <household name>:** read-only rows for the members: display name + email, "Tú" tag on yours. An unused invite adds a row with its email and "Invitación pendiente · vence el <date>" (or "Invitación vencida"); the person has no name yet because their user is created when they register.
- No sessions list in v1 ("Cerrar sesión" in Más signs out this device only).

**New recovery codes screen** (shown after "Generar códigos nuevos" and at the end of registration, §4.14):
- Title "Códigos de recuperación"; caption "Si pierdes todos tus dispositivos, entras con uno de estos códigos y registras una llave de acceso nueva. Cada código sirve una sola vez."
- Warning box: "Solo los verás esta vez. Guárdalos en tu gestor de contraseñas o en un lugar seguro."
- **10 codes**, 8 characters shown as `xxxx-xxxx`, lowercase letters and digits without look-alikes (no `0 o 1 l i`), monospace, two columns.
- **Copiar** (all codes, one per line) and **Compartir…** (Web Share API: iOS share sheet, e.g. to save in Passwords/Notes; hidden where unsupported).
- **"Ya los guardé"** checkbox enables **Listo**. Leaving the screen any other way asks "¿Ya guardaste tus códigos? No podrás volver a verlos."

### 4.14 Acceso (invite, login, recovery, session expiry)

Mockups: canvas page "Pantallas: Acceso". Full-screen flows: no tab bar or sidebar. **Phone:** content stacked on `canvas`, primary button at the bottom (thumb reach). **`tablet` and desktop:** the same content in a centered `surface` card ~400 px wide on `canvas`; no separate design.

**First use.** Each person's first screen is **Aceptar invitación**, opened from the link the seed/CLI script prints. Any device works, but the iPhone is recommended: passkeys sync through the password manager (iCloud Keychain), so one created on the iPhone also works on the Mac with the same Apple ID. On a device without the passkey, the browser's own passkey dialog offers signing in with the phone (QR code + Face ID); a passkey for that device can then be added in Mi cuenta (4.13).

**Aceptar invitación** (`/invite/:token`)
- App icon, title "Te invitaron a Finanzas YG", "Hogar **<household name>**. Crea tu llave de acceso para entrar con Face ID, sin contraseña."
- **Tu nombre** (required, placeholder "Cómo te verá la otra persona"; becomes `display_name`) and **Correo** (from the invite, read-only).
- **"Crear llave de acceso"** (primary, Face ID glyph) → WebAuthn registration → the new recovery codes screen (4.13) → on iPhone Safari only, the install screen below → Inicio. Caption: "Después te daremos 10 códigos de recuperación para guardar."
- Invalid, expired or used token: the form is replaced by "Esta invitación ya no es válida. Pide una nueva." (API codes `invite_invalid`, `invite_expired`, `invite_used`, all shown with that one message).
- Cancelling the Face ID prompt leaves the form as it was; other WebAuthn errors show a toast "No se pudo crear la llave de acceso. Intenta de nuevo."

**Agrégala a tu pantalla de inicio** (only in iOS/iPadOS Safari when not running standalone; shown once after registration or recovery. iPadOS Safari reports a Mac user agent, so detect it as "Macintosh" with `navigator.maxTouchPoints > 1`)
- iOS has no install prompt, so the screen explains it: caption "Así se abre como una app, a pantalla completa. Al abrirla desde el ícono, entra una vez con tu llave de acceso." (the installed app does not share Safari's session cookie).
- Three numbered steps with the matching iOS glyphs: "Toca **Compartir** en la barra de Safari", "Elige **Agregar a inicio**", "Toca **Agregar**".
- "Ahora no" continues to Inicio. Not shown on desktop computers, other browsers, or inside the installed app.

**Iniciar sesión** (`/login`)
- App icon, "Finanzas YG" and the tagline "Las finanzas de la casa, quincena por quincena." (**to review** with feedback).
- One primary button **"Entrar con llave de acceso"**: no email field (discoverable credentials; the OS shows the saved passkeys). Link **"¿Perdiste tus dispositivos? Usa un código"** → `/recover`.
- Cancelled prompt: nothing happens. Failure: toast "No se pudo entrar. Intenta de nuevo." Rate limited: "Demasiados intentos. Espera unos minutos." (`rate_limited`).
- After login: go to `next` if present, else Inicio.

**Session expiry**
- Sessions last 60 days, sliding (DATA_MODEL §4), so this is rare. Any API `401` sends the user to `/login?next=<current path>` with a notice card above the button: "Tu sesión terminó. Entra de nuevo para seguir donde estabas."
- **No draft saving in v1:** a form open when the session ends is lost (kept simple on purpose).

**Recuperar acceso** (`/recover`; back "‹ Iniciar sesión")
- Title "Recuperar acceso"; caption "Escribe tu correo y uno de tus códigos de recuperación. Luego crearás una llave de acceso nueva en este dispositivo."
- **Correo** and **Código** (monospace; formatted while typing or pasting as `xxxx-xxxx`: lowercase, spaces and punctuation dropped, 8 characters max; fewer than 8 → "Escribe los 8 caracteres del código"). Caption: "Al crear la llave de acceso, el código queda usado y ya no sirve."
- **Continuar** → code check → Face ID registration of a new passkey → (install screen on iPhone Safari) → Inicio, with a toast "Te quedan <n> códigos". With 3 or fewer left, Inicio shows a card "Te quedan pocos códigos de recuperación" linking to Mi cuenta.
- Wrong email or code: one message, "Correo o código incorrecto" (`invalid_recovery_code`); rate limited as in login. The code is only used up once the passkey is saved (DATA_MODEL §4).

### 4.15 Presupuestos (build step 7)

Mockups: canvas page "Pantallas: Presupuestos y Gasolina".

**List** (`/budgets`, pushed from Más; back "‹ Más", ＋ opens Nuevo presupuesto).
- Caption: "Lo gastado en el mes, con tarjeta o efectivo. Fijos y meses sin intereses no cuentan." (DATA_MODEL §5.1).
- Month switcher card "‹ Diciembre 2026 ›" (calendar months, not quincenas), defaults to the current month.
- **Only the viewer's budgets:** two groups, **"Tuyos"** (`responsible_user_id` = viewer) and **"Ambos"** (shared, `NULL`). The other person's own budgets are not shown to the viewer.
- Rows, ordered by % used (highest first): category; a 6 px bar; "$<spent> de $<budget> · <n>%"; on the right "Quedan $<x>" (muted), or **"Te pasaste −$<x>"**. Bar and right text in `accent` below 90%, `warning` from 90% (these are the Inicio warnings, 4.1), `negative` past 100%.
- Tapping a row opens the budget's month detail: the same bar on top, then that month's expenses counted toward it (by day, as in 4.3), and an **"Editar presupuesto"** button.
- Empty: "Aún no tienes presupuestos" + "Agregar presupuesto". A month before a budget started shows only the budgets active then.

**Form** (sheet; `/budgets/new`, `/budgets/:id`), title "Nuevo presupuesto" / "Editar presupuesto":
1. **Monto al mes** (large input).
2. **Categoría** (required, picker).
3. **Para quién:** segmented **Yo · Ambos**, default Yo (no option for the other person). Caption: "Cuenta lo que se gaste en <categoría> marcado como “<Yo: tuyo | Ambos>”, con tarjeta o efectivo. Fijos y meses sin intereses no cuentan."
4. **Desde** (month, default current) / **Hasta** (optional, "Sin fin").
5. **"Así va <mes>":** live preview of the current month with the entered amount ("$3,712.80 de $4,000.00 · 93%" with the bar); caption "Desde el 90% aparece un aviso en Inicio."
6. Guardar. Edit mode: "Guardar cambios", the **"¿Cambió el monto?"** dialog and Historial of 4.7, and "Eliminar presupuesto" (confirmation).
- One active budget per category and person: a duplicate gets "Ya tienes un presupuesto de <categoría> para <ti | ambos>" (API code `budget_exists`).

### 4.16 Gasolina (build step 8)

Mockups: canvas page "Pantallas: Presupuestos y Gasolina". **One vehicle in v1:** no vehicle list or switcher (the `vehicles` table stays, for later).

**First use:** the screen shows "Agrega tu vehículo" with a name field (e.g. "Taos") and Guardar. Afterwards the vehicle name is shown on the summary card; tapping it opens a "Cambiar nombre" dialog.

**Screen** (`/fuel`, pushed from Más; back "‹ Más", ＋ opens Nueva carga). Segmented control **Cargas · Resumen**.
- **Cargas:**
  - Summary card for the current month: "<vehicle> · <mes>", **km/L** in large type with the previous month's value beside it ("noviembre: 12.1"), then Gastado / Recorrido / Por km.
  - Fill-ups grouped by month, newest first. Row: "<day> · <station>" (+ **"Parcial"** tag when not a full tank); second line "<liters> L · $<price>/L · <odometer> km"; third line "<km since previous> km · <km/L>" (km/L only between full tanks, DATA_MODEL §5.2); amount on the right. Tapping opens the edit sheet.
- **Resumen:** a table by month (Gastado, Litros, Km, km/L, $/km; last 12 months, scrolls horizontally on the phone) and a **"Por gasolinera"** list (visits, average $/L, average km/L), ordered by visits.
- Empty: "Aún no hay cargas. Toca ＋ para registrar la primera."

**Nueva carga** (sheet; `/fuel/new`, `/fuel/:id`), title "Nueva carga · <vehicle>":
1. Grouped fields: **Total pagado**, **Litros** (3 decimals), **Odómetro (km)** (integer), **Fecha** (default today), **Tanque lleno** switch (default on). Caption: "Última carga: <km> km el <date>." Odometer must be higher than the previous one ("El odómetro debe ser mayor a <km> km", `odometer_not_increasing`).
2. **Live results card** (accent tint): Por litro, Recorrido (km since the previous fill-up) and Rendimiento (km/L; "—" when this or the previous tank is partial).
3. **Gasolinera** (optional): chips with recent stations (up to ~5) + "Otra…" (text field).
4. **"Registrar también como gasto"** switch, **default on**. Caption: "Se guarda en Transporte, con el pago y la persona que elijas." When on: **Pago** chips (as in Nuevo gasto) and **Para quién** (Yo · Ambos · other person, default Yo). Saving creates the fuel log and the expense (category Transporte, description "Gasolina · <station>", amount = total, date = fill-up date) in one transaction (DATA_MODEL §5.2).
5. **"Más datos (autonomía, notas)"** expands: Autonomía antes / después (km) and Notas.
6. Guardar → toast "Carga guardada". Edit mode: "Guardar cambios" (changes to amount or date update the linked expense too) and "Eliminar carga", whose confirmation asks whether to also delete the linked expense ("Eliminar también el gasto de $918.71").

## 5. Shared components and patterns

Mockup: canvas page "Componentes" (every component in its states, light and dark side by side). Built once in step 1c as shared components; screens only compose them.

**Containers: which one to use**

| Container | Used for | Phone (< 600 px) | `tablet` and `lg` |
|---|---|---|---|
| **Sheet** | Every create/edit form (Nuevo gasto, Nuevo ingreso, Editar tarjeta…) | Bottom sheet, almost full height (top 44 px leave the screen behind visible), `rounded-sheet` top corners, grabber, dimmed backdrop (`rgb(0 0 0 / 0.4)`) | Centered modal ~540 px wide, `rounded-card`, same content |
| **Stacked sheet** | A step that belongs to an open form (Liquidar) | A second sheet over the first; closing it returns to the first | Second modal over the first |
| **Dialog** | Confirmations, one-field edits (rename), blocked actions ("Entendido") | Centered, 300 px wide, `rounded-card` | Same |
| **Pushed page** | Lists and details (Ingresos, card detail) | Full screen with back button | Content column (§2) |

- Sheet header: "Cancelar" (accent text) on the left, title centered (`title`), nothing on the right: the save button is always the primary button at the bottom. A sheet closes with Cancelar, swipe down on the grabber/header, Escape, the browser back, or tapping the backdrop on `tablet`/`lg`.
- **Unsaved changes:** closing a sheet with edited fields asks "¿Descartar los cambios?" (Nuevo gasto: "¿Descartar este gasto?") with "Descartar" (red) and "Seguir editando". An untouched form closes without asking.
- Dialogs: title (`title`, centered), optional message (`table` size, muted), buttons stacked full width (iOS alert style): the main action first, "Cancelar" last. A destructive main action is red text, never a filled red button. Blocked dialogs have only "Entendido". Escape or tapping the backdrop is the same as Cancelar.
- Focus is trapped inside an open sheet or dialog and returns to the element that opened it when it closes.

**Buttons**
- **Primary:** full width, 50 px tall, `accent` fill with `on-accent` text, `title` weight 600, `rounded-control`. One per screen or sheet, at the bottom of forms (thumb reach).
- **Secondary:** same size, `accent` text on an accent tint (accent at ~12% opacity). Example: "Liquidar…".
- **Text button:** `accent` text, no background, min 44 px tall. Example: "Archivar tarjeta", "Agregar".
- **Destructive text button:** `negative` text, centered under the primary button. Example: "Eliminar gasto". Deleting always goes through a confirmation dialog.
- **Header buttons:** text ("Cancelar", "Editar", "Listo") or icon-only (＋, with `aria-label`), 44×44 touch area.
- **States:** pressed = 70% opacity (no hover dependence; hover is a slight darkening for mice only); disabled = 40% opacity and not focusable by tap; **saving** = spinner + "Guardando…" ("Liquidando…", "Eliminando…"), the button and the whole form disabled until the API responds.

**Form fields**
- Layout follows the §4 mockups: **iOS grouped rows** on `surface` cards (`surface-2` inside sheets in dark mode), label on the left, value on the right, 44 px min height, 0.5 px separators inset 14 px. Segmented controls and chips sit outside the cards with a small `caption` label above them.
- **Amount field:** large centered input (34/40 bold, tabular), label "Monto" above it in `caption`. `inputmode="decimal"`, accepts `,` or `.` as decimal separator while typing, max two decimals, formatted as `$1,234.56` on blur. Placeholder `$0.00`.
- **Text field row:** label left, input right-aligned; `body-lg` (17 px, so iOS doesn't zoom). Long text fields (Notas) use a multi-line row under the label.
- **Picker row:** label, current value in `ink-muted`, chevron. Tapping opens a list (in a sheet on the phone, a popover anchored to the row on `tablet`/`lg`) with a checkmark on the selected item. Used for Categoría. Empty optional value shows "Sin categoría" / "Ninguna".
- **Segmented control:** 2–4 options (more → chips), 32 px tall inside a 36 px track (the whole control row is ≥ 44 px with its padding), selected segment raised (`surface` + light shadow; dark `#636366`). `role="radiogroup"` semantics.
- **Chips:** single choice from a list that can grow (Pago, Gasolinera, recent descriptions), `rounded-full`, 36 px tall (44 px touch area with spacing), horizontal scroll without a visible scrollbar. Selected = `accent` fill + `on-accent` text; unselected = `surface` with `line` border.
- **Switch:** iOS-style, on = `accent`; off track = `#E9E9EA` light / `#48484A` dark (not `surface-2`, which would vanish against dark grouped rows), white knob in both. Always in a row with its label; a caption under the card explains what it does when it matters.
- **Date (day):** the **native** `<input type="date">` (iOS wheel/calendar, desktop browser picker), shown as a row with the formatted value ("Hoy, 6 dic"; §6) and the native input stretched invisibly over the row.
- **Month:** a **custom month picker**: popover/sheet with "‹ 2027 ›" and a 3×4 grid of months ("ene" … "dic"); selected = `accent` fill; current month = `accent` outline; months outside the allowed range are disabled. Optional months ("Hasta") add a "Sin fin" button at the bottom.
- **Day of month (1–31):** a 7-column grid of numbers in the same popover/sheet (Día de corte, Fecha límite). Caption under it: "Si el mes es más corto, cuenta el último día."
- **Focus:** every focusable element shows a 2 px `accent` focus ring (`:focus-visible`, offset 2 px); inside grouped rows the ring is drawn inside the row.

**Validation and errors**
- Client-side validation runs **on the save attempt**, not while typing. Each invalid field gets a `negative` message under its card/control in `caption` size (with `aria-describedby`), the row label turns `negative`, and the form scrolls to and focuses the **first** invalid field.
- After the first save attempt, a field re-validates as it changes, so the message disappears as soon as it is fixed.
- Messages are short and say what to do: "Escribe un monto mayor a $0", "Escribe un nombre", "Elige una tarjeta".
- **API errors** (`{"code": "..."}`; `src/i18n/es.ts` maps every code to Spanish):
  - **Field codes**, shown under the field like a client error: `payment_method_name_taken`, `category_name_taken`, `budget_exists`, `odometer_not_increasing`.
  - **Blocking codes**, shown in a dialog with "Entendido" whose message lists what blocks the action (data comes with the error): `payment_method_in_use`, `category_in_use`, `last_passkey`.
  - **Auth codes** (`invite_*`, `invalid_recovery_code`, `rate_limited`) are handled on their screens (§4.14).
  - `401` → `/login?next=…` with the "Tu sesión terminó" notice (§4.14).
  - Any other code or `5xx` → error toast "Algo salió mal. Intenta de nuevo."
  - **No connection** (request fails without a response) → error toast "Sin conexión. Revisa tu internet e intenta de nuevo."
  - In every case the form stays open with its data and the button re-enabled.

**Toasts**
- **Top center** at every width, below the safe area (status bar/notch); max width 360 px. `surface` (`surface-2` in dark) card, `rounded-card`, `shadow-float`, a 20 px icon (check in `income`, alert in `negative`) and one line of text.
- Success toasts last ~3 s, error toasts ~5 s; swipe up or tap to dismiss. **One at a time:** a new toast replaces the current one.
- Announced to screen readers (`role="status"`; errors `role="alert"`).
- Used for the result of an action ("Gasto guardado", "Compra liquidada", "Llave de acceso agregada") and for errors that don't belong to a field. Not used for anything the user must act on (that is a dialog).

**Lists and display**
- **Grouped list card:** `surface`, `rounded-card`, rows ≥ 44 px, separators inset to the text. Row variants: one line (label + value/chevron), two lines (title + `caption` subtitle in `ink-muted`), with an amount right-aligned (`body`, tabular), with tags.
- **Section header** above a card: `caption` label in `ink-muted` on the left, subtotal on the right (tabular). Inside dense tables (Pronóstico) the header row uses `surface-2`.
- **Tags/badges:** `rounded-full`, `caption` weight 500, 20 px tall: "Ambos" = accent tint, other person's name / "Fondo" / "Parcial" / "Este dispositivo" / "Tú" = neutral tint (`surface-2`).
- **Collapsed group row:** "Terminados (3)" with a chevron that rotates when expanded.
- **Swipe action:** swiping a row left reveals a red "Eliminar" button (80 px); details in §7.
- **Progress bar:** 4 px (rows) or 6 px (cards) tall, `rounded-full`, neutral track (`line` at 50%); fill `accent` below 90%, `warning` from 90%, `negative` past 100%.
- **Period switcher card:** "‹ Quincena del 1 al 15 dic ›" (or "‹ Diciembre 2026 ›") with 44 px arrow buttons.
- **Summary card:** label in `caption`, main figure in `display`, secondary figures in two or three columns under a separator.

**Loading, empty and error states**
- **Loading:** skeletons shaped like the content (grey bars with the card/row geometry, a slow pulse that is off under reduced motion). No full-screen spinners. Skeletons appear only if loading takes more than ~300 ms, to avoid flashing.
- **Refetch** (returning to the app, reopening a screen): the current data stays visible while it refreshes; no skeletons.
- **Empty state:** centered in the content area: one `title` line ("Aún no hay ingresos"), an optional `table`-size explanation, and the action button when there is one ("Agregar ingreso", primary style but auto width).
- **Load error:** the card or list is replaced by "No se pudo cargar" + a "Reintentar" text button; the rest of the screen stays usable.

## 6. Data display conventions

All formatting lives in one module (`src/lib/format.ts`) so every screen formats the same way; screens never call `Intl` or build date strings themselves.

**Money (MXN)**
- Always two decimals with thousands separators: `$1,234.56`, `$0.50`, `$12,000.00`. Never abbreviated (no "12.5k"), also in `display` size.
- Built on `Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN' })`, which gives `$1,234.56`. The amount comes from the API as a **decimal string** (`"1234.56"`, never a JSON number) and is formatted without going through floating-point arithmetic for sums; the backend does the math (`Decimal`) and the frontend only formats.
- **Negatives:** a real minus sign `−` (U+2212) before the `$`: `−$1,234.56`, in `negative` color (§1). Intl's hyphen (`-$1,234.56`) is replaced. Only balances and overruns are ever negative ("Saldo", "Te pasaste −$240.00"); outflows are shown as positive amounts in `ink` under a label that says they are outflows.
- **No `+` sign** on income; it is told apart by its label and `income` color.
- **Grid cells (Pronóstico):** no `$` (`1,234.56`, `−1,234.56`), to keep columns narrow; the `$` appears in totals outside the grid and in every other screen.
- Amounts are right-aligned with tabular figures in every list and table, and never wrap or truncate (`white-space: nowrap`); the text next to them truncates instead.
- **Input:** while typing, the amount field shows what was typed (digits and one decimal separator, `.` or `,`); on blur it is reformatted (`1234.5` → `$1,234.50`). The value sent to the API is the decimal string `"1234.50"`.

**Empty, zero and unknown**
- **Grid cell with no charge:** empty (not `0.00`, not `—`), per DATA_MODEL §6.5.
- **A total or summary that is zero:** `$0.00` (e.g. "Gastado $0.00" in an empty quincena).
- **A row with nothing to show** (a card with no expenses in its next payment, Gastos › Tarjetas): `—` in `ink-muted` with a caption ("Sin gastos").
- **A value that can't be computed** (km/L after a partial tank, a % of a missing budget): `—`.

**Per-person shares (50%)**
- Inicio and Pronóstico show the viewer's share; shared items count at 50% (DATA_MODEL §6.3). Gastos, Meses sin intereses, Gastos fijos and Presupuestos rows show **full amounts** (§4.3).
- **Rounding:** each shared item's half is rounded to cents **per row**, half up (`$689.27 × 0.5 = 344.635 → $344.64`), and totals are the sum of those rounded rows. So every column adds up exactly as shown, the way the spreadsheet does. The two people's halves may differ from the full amount by one cent; that is accepted. (Rule recorded in DATA_MODEL §6.3.)
- Rows that count at 50% carry the "Ambos" tag; the screen caption explains it once ("Tu parte: lo marcado “Ambos” cuenta al 50%"). The full amount is not shown next to the share.

**Dates** (always in the household time zone, `America/Mexico_City`; "today" comes from it, not from UTC)
- **Month names:** a fixed table, not Intl's abbreviations (which vary by browser and use `sept.`): short `ene feb mar abr may jun jul ago sep oct nov dic` (no period, lowercase); long `enero … diciembre`. Capitalized only at the start of a line or title ("Diciembre 2026").
- **A day** (expense dates, rows): "Hoy", "Ayer", otherwise "5 dic"; days in another year add it: "5 dic 2025". In day-group headers the relative word comes first: "Hoy, 6 dic", "Ayer, 5 dic", then "3 dic". Weekdays are not shown.
- **A month** (Desde/Hasta, ranges, `n/total` captions): "dic 2026"; month switchers and screen titles use the long form "Diciembre 2026".
- **Date and time** ("Registrado por … · <fecha, hora>"): "6 dic, 4:05 p.m." (12-hour clock with `a.m.`/`p.m.`, as usual in Mexico).
- **Relative times** only where recency matters (passkey "usada hoy / hace 3 días", then the date after 30 days).
- Date-only values from the API (`"2026-12-06"`) are parsed as local calendar dates, never with `new Date("2026-12-06")` (which is UTC midnight and shows the previous day in Mexico).

**Quincenas (pay periods)**
- A period is `(period_month, pay_half)`: half 1 = days 1–15, paid on the 15th; half 2 = day 16 to the end of the month, paid on the last day (28, 29, 30 or 31).
- **As a span of days** (period switchers, Gastos efectivo, Pronóstico quincena view): short "Quincena del 1 al 15 dic", "Quincena del 16 al 31 dic" (real last day: "del 16 al 28 feb"); the Inicio header caption uses the long month ("Quincena del 1 al 15 de diciembre"). The year is added only when it isn't the current one ("Quincena del 1 al 15 ene 2027").
- **As a payday** (when something is charged or paid): "se paga el 15 dic", "pago 31 dic", "<payday> · próximo pago". `pay_half` alone (cards, recurring items): "el 15" / "a fin de mes"; segmented options "15 · Fin de mes".
- **Grid headers:** month row "Dic 2026", day row "15" / "31" (the real last day); the current quincena adds "· hoy" on desktop.
- "Días para el pago": "Faltan 9 días para el 15 dic", "Falta 1 día…", "Hoy es día de pago".

**Other numbers**
- Integers and counts: `1,234` (es-MX grouping). Plurals are always handled ("1 gasto", "3 gastos"; "1 mensualidad"); the strings live in `es.ts` with singular and plural forms.
- Percentages: whole numbers without a space, "93%" (Intl's es-MX output adds a space, so it is formatted by hand).
- Liters: three decimals, "42.315 L"; price per liter "$23.89/L"; odometer and distance as integers "45,210 km"; efficiency one decimal "12.1 km/L"; cost per km "$1.97/km".
- Installment progress: `3/18` in grid cells; "3 de 18" in text.

**Long text and truncation**
- **Length limits** (enforced by the form and the API, DATA_MODEL validation rules): names of cards, categories, incomes, recurring items, plans, stations, vehicle and household: 40 characters; expense description 60; display name 30; notes 500; passkey label 40.
- In list rows, the **title truncates with an ellipsis** on one line; the amount and tags never shrink. Subtitles also truncate on one line.
- **Pronóstico first column:** fixed width (desktop 220 px, `tablet` 180 px, phone 132 px); names truncate with an ellipsis, the "Ambos" badge and `n/total` stay visible. The full name shows in a tooltip on hover (desktop) and in the item's edit sheet (tap).
- **Recent-description chips:** max ~20 characters, ellipsis.
- Titles of pushed screens (card name, budget category) wrap to two lines at most, then ellipsis; they never shrink the font.
- Notes are shown in full (multi-line) wherever they appear.

## 7. Interaction and feel

Goal: feel like a native iOS app on the iPhone, calm and fast on desktop. Motion explains where things come from; nothing animates just to decorate.

**Motion**

| What | Animation | Duration / easing |
|---|---|---|
| Sheet opens / closes | Slides up from the bottom; backdrop fades in | 350 ms open, 250 ms close; `cubic-bezier(0.32, 0.72, 0, 1)` (iOS sheet curve) |
| Centered modal (`tablet`, `lg`) | Fades in and scales 0.96 → 1 | 200 ms, ease-out |
| Dialog | Fades in and scales 1.05 → 1 (iOS alert) | 200 ms, ease-out |
| Pushed screen | Slides in from the right over the previous one (which shifts slightly left); back reverses it. View Transitions API, no animation where unsupported | 300 ms, same curve as the sheet |
| Tab switch | None (instant, as in iOS) | — |
| Toast | Slides down from the top and fades; leaves upward | 250 ms in, 200 ms out |
| Section collapse / expand (Pronóstico, "Terminados (n)") | Height + chevron rotation | 200 ms, ease-out |
| Deleted row | Collapses its height after the dialog confirms | 200 ms |
| Progress bars | Width grows from 0 on first render only | 400 ms, ease-out |
| Skeleton | Slow opacity pulse | 1.5 s loop |

- Animations use only `transform` and `opacity` (plus height for collapses), so they stay smooth on the iPhone.
- **Reduced motion** (`prefers-reduced-motion: reduce`): no slides, scales or pulses. Sheets, modals, dialogs and toasts just fade (150 ms); pushed screens and collapses change instantly; progress bars render at their final width.
- Animations never block input: a tap during a transition acts on the destination.

**Touch and gestures**
- **Press feedback:** list rows highlight with `surface-2` while pressed (iOS style); buttons drop to 70% opacity. Feedback appears on touch start, not after a delay.
- **Swipe to delete** (expense rows, §4.3):
  - Dragging a row left follows the finger and reveals the red "Eliminar" button (80 px). Releasing past 40 px snaps it open; less snaps it closed.
  - A long swipe (past ~60% of the row) opens the confirmation dialog directly. Nothing is deleted without the dialog.
  - Only one row is open at a time; scrolling, tapping elsewhere or swiping another row closes it. Tapping an open row closes it instead of opening the edit sheet.
  - The gesture only starts when the movement is mostly horizontal (angle < 30°), so vertical scrolling is never captured.
  - With a mouse there is no drag: delete from the edit sheet ("Eliminar gasto"), which every swipe action also has (§2).
- **Sheet drag to dismiss:** the sheet follows the finger from the grabber or header; released past 25% of its height, or with a fast downward flick, it closes (asking "¿Descartar…?" first if there are changes). Dragging up rubber-bands. Scrolling the form content does not drag the sheet.
- **Back:** the back button and the browser/system back always work; there is no custom edge-swipe gesture (§3).
- **No long-press menus, no pull-to-refresh** (§2), no double-tap actions in v1.
- **Haptics:** none in v1. iOS Safari gives web apps no vibration API, so all feedback is visual.

**Scrolling and headers**
- Tab roots and pushed screens use the iOS **large title**; when it scrolls out of view, a compact bar appears at the top with the title centered (`title` size) over a translucent `tabbar`-colored background with blur. The back button lives in that bar.
- Each tab keeps its scroll position (§3); pushed screens open at the top; returning from a pushed screen restores the list's position.
- `overscroll-behavior: none` on the page, so the whole app doesn't bounce away from the tab bar; lists inside still bounce naturally.

**Keyboard and focus**
- Opening **Nuevo gasto** focuses the amount field **inside the tap handler** (iOS only shows the keyboard when focus happens during the user's tap), so the decimal keypad is up as the sheet slides in.
- The return key goes to the next field ("Siguiente", `enterkeyhint="next"`); on the last field it saves (`enterkeyhint="done"`).
- When the keyboard opens, the focused field scrolls into view above it; the primary button stays at the bottom of the scrolling content (it is not pinned above the keyboard).
- Desktop shortcuts: **Esc** closes the top sheet or dialog (with the discard check), **⌘/Ctrl + Enter** saves the open form. No other shortcuts in v1.

**Saving and data freshness** (v1 is online-only, CLAUDE.md)
- **No optimistic updates:** the UI changes only after the API confirms. While saving: the button spinner and disabled form of §5; then the sheet closes, the toast appears and the screen underneath refetches.
- Double submits are impossible: the form is disabled while a request is in flight.
- Data is refetched when a screen opens and when the app returns to the foreground (§2); data already on screen stays visible while it refreshes (§5).
- Deletes and other changes made on one device appear on the other on its next refetch; no live sync in v1.

**No connection**
- When the device goes offline (`navigator.onLine` / `offline` event), a slim bar appears under the status bar on every screen: **"Sin conexión"** (neutral `surface-2` with an icon, not red). It disappears when the connection returns, and the current screen refetches.
- Screens stay usable for reading what is already loaded; saving still tries and fails with the "Sin conexión…" toast (§5), keeping the form intact.
- **No service worker in v1:** every full launch loads the latest app files from the server, so a deploy is picked up on the next launch with no stale cached version. Opening the installed app with no connection at all shows the browser's own error page; accepted (the app can't do anything offline anyway). Revisit if that becomes annoying.

## 8. Accessibility

Target: **WCAG 2.2 AA** in spirit. Both users are sighted, so the semantic rules below are kept because they are cheap when built in from the start (and they also give keyboard support and work with iOS Speak Screen), while testing with VoiceOver (the iOS/macOS screen reader) is a one-time pass, not a per-step check. Much is already set by §1–§7; this section collects the rules.

**Color and contrast**
- Every text color passes 4.5:1 against `surface` in both themes (§1 table); `display`/`title-lg` text would only need 3:1 but uses the same tokens anyway.
- Focus ring (`accent`) and the selected state of chips, segments and switches are ≥ 3:1 against their background. Separators, the unselected chip border and the off switch track are decorative: the control is identified by its text label and position, as in iOS.
- **Color never carries meaning alone:** negatives have `−`, budget states have text ("Quedan…", "Te pasaste…"), income has its label, warnings have a text message, tags are words, the current quincena column says "hoy".

**Text size and zoom**
- **Follows the iPhone's text size** (Settings › Display & Brightness › Text Size): the root font uses `-apple-system-body` on Apple devices and every size in the type scale (§1) is in `rem`, so the whole app scales with it. Supported up to the largest standard size (about 135%); the larger accessibility sizes are capped there, because the dense tables can't reflow beyond it.
- Layouts must survive that 135%: rows grow in height instead of clipping, two-column figures wrap to one column, amounts never truncate (labels do, §6).
- **Pinch zoom stays enabled** (§2); desktop browser zoom to 200% reflows without horizontal page scrolling (the Pronóstico grid scrolls inside its own container, as it already does).
- Inputs are ≥ 16 px, so iOS never auto-zooms on focus (§1).

**Touch and pointer**
- Tap targets ≥ 44×44 px (§1, §2), including the period-switcher arrows, chip rows, the day/month pickers and the icon buttons in headers. Adjacent targets have at least 8 px between them or share an edge without overlap.
- Every gesture has a button alternative: swipe to delete → "Eliminar" in the edit sheet; sheet drag down → "Cancelar"; nothing depends on hover.

**Screen readers (VoiceOver)**
- `<html lang="es-MX">`, so VoiceOver reads in Mexican Spanish. Amounts are real text (`−$1,234.56` is read as "menos 1,234 pesos 56 centavos"), never images.
- **Semantic HTML first:** real `<button>`, `<a>`, `<label>`, `<input>`, headings in order (one `<h1>` per screen: its large title), lists as `<ul>`, the Pronóstico grid as a `<table>` with `<th scope="col">` (quincenas) and `<th scope="row">` (row names).
- Icon-only buttons have Spanish `aria-label`s ("Agregar ingreso", "Quincena anterior", "Quincena siguiente", "Nuevo gasto" for the ＋ tab).
- **Controls expose their state:** segmented controls are `radiogroup`/`radio` with `aria-checked`; chips are radios in a group named by its label ("Pago"); switches are `role="switch"` (a native checkbox underneath); collapsible sections and "Terminados (n)" use `aria-expanded`; the active tab/sidebar item has `aria-current="page"`.
- **Progress bars** are `role="progressbar"` with `aria-valuetext` in words ("62% usado, quedan $1,512.00").
- **Tags** are read as part of the row ("Sam's, Ambos, BBVA G, Supermercado, 689 pesos 26 centavos"); each list row is one focusable element with a combined label, so VoiceOver doesn't stop on every fragment.
- **Sheets and dialogs:** `role="dialog"` + `aria-modal="true"`, labelled by their title; focus moves into them on open (to the first field, or the dialog's title), is trapped while open and returns to the opener on close (§5). Content behind them is `inert`.
- **Toasts:** `role="status"` (success) / `role="alert"` (errors), §5. Loading regions are `aria-busy="true"` with skeletons hidden from screen readers; the "Sin conexión" bar is announced once when it appears.
- **Navigation:** on every route change, the document title becomes "<Pantalla> · Finanzas YG" and focus moves to the screen's `<h1>`, so VoiceOver announces the new screen.
- **Validation errors:** fields get `aria-invalid="true"` and `aria-describedby` pointing to their message; required fields are marked `aria-required`. On a failed save, focus goes to the first invalid field (§5), which reads its message.

**Keyboard (desktop and iPad with keyboard)**
- Everything works with Tab / Shift+Tab, Enter/Space, Esc and arrow keys inside radio groups (segments, chips) and pickers. Visible focus ring everywhere (§5).
- A **"Saltar al contenido"** skip link is the first focusable element on `lg` (jumps past the sidebar).
- **Pronóstico grid:** the focusable elements are the section headers (collapse/expand) and the row names (open the item); individual amount cells are not tab stops (hundreds of them), but screen readers can still read the table cell by cell.
- Tab order follows the visual order; no positive `tabindex`.

**Checks during the build**
- `eslint-plugin-jsx-a11y` in the frontend lint (step 1c).
- Each build step ends with a quick pass on its screens: keyboard only on desktop, light + dark, the largest standard text size, and reduced motion on.
- **One VoiceOver pass on the iPhone** once the main flows exist (after build step 6): log in, add an expense, browse Gastos, read Pronóstico; fix what reads badly. Not repeated per step.

## 9. Copy and tone

**Voice**
- **Tú, never usted.** Two people using their own app: warm, direct, short. "Te queda esta quincena", not "Su saldo disponible".
- Plain Mexican Spanish from the spreadsheet and the bank statement, no finance jargon or anglicisms where a common word exists ("gasto", not "transacción"; "Agregar", not "Añadir").
- No exclamation marks, no emoji, no jokes in messages about money. Calm even when the balance is negative: "Te faltan $1,200.00" style facts, never "¡Cuidado!".
- Refer to people by their **display name**; never "usuario", "tu pareja" or "Usuario B". The viewer is "Yo"/"tú"; "Otra persona" appears only in mockups.

**Patterns**

| Element | Rule | Examples |
|---|---|---|
| Screen and sheet titles | Noun, sentence case | "Gastos fijos", "Nueva compra a meses" |
| Buttons | Verb in infinitive, + object when not obvious | "Guardar", "Guardar cambios", "Agregar ingreso", "Liquidar", "Reintentar" |
| Toasts (success) | Noun + past participle, no period | "Gasto guardado", "Compra liquidada", "Llave de acceso agregada" |
| Confirmations | Title as a question naming the thing; message says the consequence; button repeats the verb | "¿Eliminar «Sam's» por $689.26?" · "No se puede deshacer." · "Eliminar" |
| Blocked actions | Title says what can't be done; message says why and what to do | "No se puede archivar" · "Sears todavía tiene… Termínalos o cámbialos de tarjeta antes de archivarla." · "Entendido" |
| Validation errors | What to do, not what went wrong | "Escribe un monto mayor a $0", "Elige una tarjeta" |
| Empty states | "Aún no hay/tienes <cosa>" + action button | "Aún no hay gastos fijos" · "Agregar gasto fijo" |
| Captions | One sentence explaining the rule behind what's shown, ending with a period | "Cada tarjeta se paga siempre en la misma quincena." |
| Placeholders | Example or hint, never the label repeated | "Cómo te verá la otra persona" |

- **Sentence case everywhere** (only the first word and names capitalized), including buttons and titles. Month and weekday names lowercase inside sentences (§6).
- **Quotes:** «» around user-entered names inside messages and dialogs ("¿Eliminar «Sam's»?"); “ ” when a caption quotes a UI label ("lo marcado “Ambos” cuenta al 50%").
- Ellipsis "…" (one character) on buttons that open a further step ("Liquidar…", "Compartir…") and in progress labels ("Guardando…").
- Numbers and amounts follow §6; never spell out numbers ("3 de 18", not "tres de dieciocho").

**Glossary** (use exactly these words; the code term is in parentheses)

| Concept | UI word(s) | Avoid |
|---|---|---|
| Pay period | **quincena**; its payday "el 15" / "fin de mes" | periodo, ciclo |
| Expense (`expenses`) | **gasto** | transacción, cargo (except "cargo" for an installment charge) |
| Card / payment method (`payment_methods`) | **tarjeta**; kinds "Crédito", "Departamental" | método de pago, forma de pago |
| Cash or debit (`payment_method_id` NULL) | **Efectivo / débito** (always together, with spaced slash) | contado (that is the forecast row) |
| Logged card/cash expenses row in the forecast | **Contado** (the spreadsheet's word) | — |
| Recurring expense (`recurring_expenses`) | **gasto fijo** | recurrente, suscripción (that's a category) |
| Set-aside fund (`covers_category_id`) | **fondo apartado**, short "fondo"; "cubre <categoría>" | presupuesto (different thing) |
| Income (`incomes`) | **ingreso**; "lo recibe" | entrada, sueldo (unless it's the item's name) |
| Installment plan (`installment_plans`) | **compra a meses**; section "Meses sin intereses"; each charge "mensualidad"; early payoff "liquidar" / "liquidada" | MSI (as a label), plan, financiamiento |
| Budget (`budgets`) | **presupuesto**; "Quedan…", "Te pasaste…" | límite, tope |
| Fuel log (`fuel_logs`) | **carga** (de gasolina); "gasolinera", "tanque lleno", "rendimiento" (km/L) | recarga, registro |
| Forecast | **Pronóstico**; "saldo", "Te queda", "Total gastos" | proyección, balance |
| Shared (`responsible_user_id` NULL) | **Ambos**; question "Para quién" | compartido, mancomunado |
| Statement cut-off / due day | **día de corte**, **fecha límite de pago**, **estado de cuenta** | cierre, vencimiento (as a label) |
| Household | **hogar** | familia, grupo, cuenta |
| User account | **Mi cuenta**, "cerrar sesión", "iniciar sesión" / "entrar" | perfil, login |
| Passkey (WebAuthn credential) | **llave de acceso**, plural "llaves de acceso" (the word iOS, macOS and Chrome use in Spanish) | passkey, contraseña, clave |
| Recovery codes | **códigos de recuperación** | códigos de respaldo |
| Archive a card | **archivar** / "reactivar" | desactivar, borrar |

**Enum labels** (code → UI)

| Code | UI |
|---|---|
| `every_pay_period` / `monthly` / `one_time` | "Cada quincena" / "Mensual" / "Una vez" (segments); in row subtitles "Cada quincena" / "Mensual" / "Una sola vez · <fecha>" |
| `pay_half` 1 / 2 | "15" / "Fin de mes" (segments); "el 15" / "a fin de mes" (in sentences) |
| `credit_card` / `store_card` | "Crédito" / "Departamental" |
| responsible: viewer / NULL / other user | "Yo" / "Ambos" / <display name> |
| amount suffix by recurrence | "por quincena" / "por mes" / (none) |

**`src/i18n/es.ts`**
- One typed object, grouped by area: `common` (buttons, states), `nav`, one group per screen (`expenses`, `forecast`, `incomes`…), `enums` (the table above), `errors` (API `code` → message, §5) and `format` (month names, §6).
- Keys in English, values in Spanish. Interpolated strings are functions with typed parameters: `deleteExpenseTitle: (name: string, amount: string) => \`¿Eliminar «${name}» por ${amount}?\``. Plurals are functions too: `expenseCount: (n: number) => n === 1 ? '1 gasto' : \`${n} gastos\``.
- Seeded in step 1c with every string already written in §4–§8, so the screens are built from it rather than from literals.

## 10. Frontend library decisions

Principle: few dependencies, each doing real work; everything visual is our own Tailwind (CLAUDE.md: no component-styling library). Headless libraries (behavior and accessibility, no styles) are allowed. Exact versions are pinned when step 1c installs them.

| Need | Choice | Why |
|---|---|---|
| Routing | **TanStack Router** (file-based routes via its Vite plugin) | Type-checked links and route params (a broken link or missing param fails at compile time); search params validated with Zod (`?group=cards\|cash`, `next=`); `beforeLoad` on the authenticated layout redirects to `/login?next=…`; nested layout for the tab shell; pairs with TanStack Query. Chosen over React Router 7 for the type safety, accepting a slightly steeper start. |
| Server data | **TanStack Query** | Matches §7 exactly: refetch on screen open and on returning to the foreground (`refetchOnWindowFocus` + `visibilitychange`), keeps old data visible while refreshing, invalidates lists after a save. No optimistic updates (§7). |
| API client and types | **`openapi-typescript` + `openapi-fetch`** | TypeScript types generated from FastAPI's OpenAPI schema (`/api/openapi.json`), so the frontend never hand-writes DTOs (like NSwag in .NET). A thin wrapper maps errors to the `code` handling of §5 and `401` to the login redirect. |
| Forms | **React Hook Form + Zod** | RHF's `mode: 'onSubmit'` + `reValidateMode: 'onChange'` is exactly §5's validation timing; focuses the first invalid field; Zod schemas hold the client rules (length limits of §6, amount > 0). Server field errors are set with `setError`. |
| Sheets, dialogs, popovers, radio groups, switch | **Radix UI primitives** (headless) | Focus trap, `aria-modal`, inert background, Esc, focus return and keyboard handling done right (§5, §8). Styled entirely with our Tailwind classes. The sheet's drag-to-dismiss and the row swipe are our own small pointer-event code (§7). |
| Toasts | **Sonner** | Top-center, `visibleToasts={1}`, swipe to dismiss, `role="status"`/`alert`, durations per type (§5); rendered unstyled with our classes. |
| Icons | **Lucide** (`lucide-react`) | Outline, round caps, `currentColor`, stroke width set to 1.8 (§1); tree-shaken, only used icons ship. Custom glyphs (Face ID, iOS share) as inline SVG. |
| Passkeys | **`@simplewebauthn/browser`** | Already fixed by CLAUDE.md. |
| Animation | **None** (CSS transitions + View Transitions API) | §7's motion is all `transform`/`opacity`; no motion library needed. |
| Dates | **None** (`Intl` + our `format.ts`) | Values are date-only strings (`YYYY-MM-DD`) and months; quincena math is a few pure functions; month names come from our table (§6). |
| Money math | **None**; integer cents for previews | The backend is the source of truth (`Decimal`). Live previews in forms (Mensualidad = total ÷ months, price per liter) convert the typed decimal string to integer cents, compute, round half up, and format; never `parseFloat` on money. |
| Charts | **None in v1** | Budgets and fuel use bars and tables (§4.15–4.16). |
| Global state | **None** | Server state lives in TanStack Query, view state in the URL (§3) and component state; the signed-in user comes from a `useSession` query. |
| PWA | **A static `manifest.webmanifest`** in `public/` + the `<meta>`/icon tags of §2 | No plugin needed without a service worker (§7). |
| Tests | **Vitest + Testing Library** | Unit tests for `format.ts`, quincena helpers and money previews; component tests for forms. End-to-end tests (Playwright) only if needed later. |
| Lint and format | **ESLint** (flat config, `typescript-eslint`, `react-hooks`, `jsx-a11y`) + **Prettier** with `prettier-plugin-tailwindcss` | `jsx-a11y` is required by §8; the Tailwind plugin keeps class order consistent. Wired to the root `pnpm lint` / `pnpm format`. |
