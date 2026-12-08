# UI Design — yg-finance ("Finanzas YG")

> Source of truth for the UI, the same way `DATA_MODEL.md` is for data. Written during build step 1d; must be approved by the user before step 1c (frontend code) begins. Mockups live in the "Finanzas YG — Visual direction" design canvas (claude.ai artifact); decisions are recorded here, not there.

**Status:** in progress (step 1d). Sections marked _Pending_ are not decided yet.

## 1. Visual direction

**Decided**
- **Style: "Híbrido"** (option C of the visual-direction canvas). iOS-native chrome (large titles, rounded grouped cards, bottom tab bar, system font) with **dense, spreadsheet-like tables inside** the cards (compact rows, tabular figures, section headers with subtotals). The full forecast grid screen uses the density of option B inside this styling.
- **Theme:** light and dark, **following the system setting** (`prefers-color-scheme`). No manual toggle in v1.
- **Accent:** indigo (`#4F46E5` light / `#8B87FF` dark), as in the mockup. To be confirmed with the full palette.
- **Font:** the system font stack (`-apple-system, "SF Pro Text", system-ui, sans-serif`); no web fonts. All amounts use `font-variant-numeric: tabular-nums` so columns align.

- Options A (iOS nativo) and B (Denso tipo hoja) stay on the canvas for comparison; the choice may still change after a second opinion.

**Proposed, pending review** (canvas page "Sistema visual (C)")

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
_Pending._

## 3. Information architecture and navigation
_Pending._ Open question: what Inicio is (summary, expense list or forecast grid).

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
