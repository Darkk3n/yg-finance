---
name: ui-design-phase
description: Checklist for yg-finance step 1d, the UI design phase that produces docs/UI_DESIGN.md before any frontend code. Use when starting or working through the UI design phase, writing or reviewing docs/UI_DESIGN.md, or checking whether the design doc is complete enough to start step 1c.
---

# Step 1d: UI design phase

An extensive design pass, not a quick chat: the goal is that no UI question is left open when development starts. Work through it with the user topic by topic, propose options with visual mockups (e.g. HTML mockups or artifacts) where a picture helps, and record every decision in **`docs/UI_DESIGN.md`**, which becomes the source of truth for the UI the same way `docs/DATA_MODEL.md` is for data. The user must approve the document before step 1c begins.

`docs/UI_DESIGN.md` must cover:

1. **Visual direction:** overall style and references, color palette (incl. semantic colors for income/outflow/balance/negative/warning), typography, spacing scale, corner radius, shadows, iconography, light/dark mode, and how all of it maps to Tailwind v4 theme tokens.
2. **Platforms and layout:** mobile-first iPhone PWA vs. desktop web; breakpoints; how each screen adapts; safe areas (notch, home indicator); standalone PWA behavior (status bar style, no browser chrome, pull-to-refresh); app icon, splash and theme color.
3. **Information architecture and navigation:** full screen list, navigation pattern (bottom tab bar, sidebar on desktop, etc.), what the home screen is, routes/URLs, back behavior, deep links.
4. **Every screen, one by one,** with layout, content, actions, and empty / loading / error states: invite acceptance and passkey registration, login, recovery codes (display and use), session expiry; household/user settings; payment methods; categories; incomes; recurring expenses; installment plans; expense entry and expense list (the most-used flow: number of taps, defaults, keyboard, quick-add); the separate cash/debit expenses screen (DATA_MODEL §5.0, e.g. a list by day); forecast grid (DATA_MODEL §6.5: horizontal scrolling, sticky first column, period headers, section subtotals, expandable "One-off" rows, `n/total` installment cells, shared-row marking, per-user switch, mobile layout); budgets; fuel tracking.
5. **Shared components and patterns:** buttons, inputs, selects, date and amount pickers, lists, cards, tables, modals vs. sheets vs. full pages, confirmation dialogs, toasts, loading indicators/skeletons, validation and error display, and the API-error-`code` → Spanish-message mapping.
6. **Data display conventions:** MXN money formatting (`$1,234.56`), negatives, `es-MX` dates, pay periods (`pay_half`), per-person 50% shared amounts, null vs. zero cells, long names and truncation.
7. **Interaction and feel:** gestures (swipe to delete/edit, if any), motion and transitions (with reduced-motion support), haptics-like feedback, saving states (v1 is online-only: loading while saving, toast on response), offline/no-connection message.
8. **Accessibility:** contrast, tap-target sizes, Dynamic Type/zoom, focus states, screen-reader labels.
9. **Copy and tone:** Spanish (Mexico) voice and terminology glossary (the words used for gasto, ingreso, quincena, meses sin intereses, etc.), seeding `src/i18n/es.ts`.
10. **Frontend library decisions that affect the UI:** routing, data fetching/caching, forms, toasts, icons, charts (if any); each confirmed with the user.
