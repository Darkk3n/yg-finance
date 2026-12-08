# UI Design — yg-finance ("Finanzas YG")

> Source of truth for the UI, the same way `DATA_MODEL.md` is for data. Written during build step 1d; must be approved by the user before step 1c (frontend code) begins. Mockups live in the "Finanzas YG — Visual direction" design canvas (claude.ai artifact); decisions are recorded here, not there.

**Status:** in progress (step 1d). Sections marked _Pending_ are not decided yet.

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

**Breakpoints** (Tailwind defaults)
- **Base (< 768 px): the primary design**, drawn at 390 px wide (iPhone).
- **`md` (768–1023 px):** the phone layout with wider margins; no separate design.
- **`lg` (≥ 1024 px):** the bottom tab bar becomes a left sidebar (~220 px) with the same destinations. Content sits in a centered column (max ~720 px). **Exception: the forecast grid uses the full width** (more periods visible at once, sticky first column kept).
- Forms that are bottom sheets on the phone open as a centered modal on `lg` (same component, different container).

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
- **Phone:** bottom tab bar with five items: **Inicio · Gastos · ＋ · Pronóstico · Más**. The center **＋** is a prominent button (accent-filled circle) that opens the "Nuevo gasto" sheet from any screen; it is an action, not a destination.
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
- *Cuenta:* Mi cuenta (name, passkeys, recovery codes), Hogar (household name, invite), Cerrar sesión.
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
| `/account` | Mi cuenta (passkeys, recovery codes) |
| `/household` | Hogar (invite the other person) |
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
_Pending._

## 5. Shared components and patterns
_Pending._

## 6. Data display conventions
_Pending._ Seen in the mockups, to confirm: `$` omitted inside grid cells, empty cells for no charge (not `0.00`), negatives in red with a `−` sign.

## 7. Interaction and feel
_Pending._

## 8. Accessibility
_Pending._

## 9. Copy and tone
_Pending._

## 10. Frontend library decisions
_Pending._
