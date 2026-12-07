# CLAUDE.md — yg-finance ("Finanzas YG")

Repo/package name: `yg-finance`. User-facing app name (PWA manifest, page titles): **Finanzas YG**.

## What this is
A private expense tracker and pay-period forecast for 2 users (a couple), replacing a spreadsheet. Installable PWA on iPhone + web on desktop. Not public, never on the App Store.

**Read `docs/DATA_MODEL.md` before writing migrations, models, schemas or endpoints.** It is the source of truth for tables, rules and scope.

## Stack
| Layer | Choice |
|---|---|
| Frontend | React + Vite + TypeScript, PWA (installable, Home Screen) |
| Styling | Tailwind CSS (v4, via the `@tailwindcss/vite` plugin). No other CSS framework or component-styling library |
| Backend | Python 3.12+, FastAPI |
| ORM / migrations | SQLAlchemy 2.0 (async) + Alembic |
| Validation | Pydantic v2 |
| DB | **Local:** Postgres in a container via `docker-compose.yml`, run with **Podman** (`podman compose up -d`). **Production:** Neon (use the **pooled** connection string) |
| Auth | Passkeys: `py_webauthn` (backend), `@simplewebauthn/browser` (frontend); session cookie `HttpOnly`, `Secure`, `SameSite=Strict` |
| Hosting | Vercel (static frontend + FastAPI as Vercel Functions), one custom domain |
| JS package manager | **pnpm** (never npm or yarn). Workspace defined in `pnpm-workspace.yaml`; version pinned via `packageManager` in the root `package.json`. Root scripts are run as `pnpm <script>`; use `pnpm bootstrap`, not `pnpm setup` (a pnpm built-in) |
| Python tooling | `uv` manages both the Python interpreter and dependencies; `ruff` for lint/format, `pytest` for tests |

v1 is **online-only**. Show a loading state while saving and a toast when the API responds.

## Language rules
- **UI: 100% Spanish (Mexico).** Every user-visible string: labels, buttons, toasts, validation and error messages shown to users, empty states, page titles, PWA manifest name, seed data users see (e.g. category names). Format money as MXN (`$1,234.56`) and dates in `es-MX`.
- **Code: 100% English.** Functions, components, files, folders, variables, types, tables, columns, enum values, API routes, JSON fields, commit messages and code comments.
- Enum values stay English in code/DB (e.g. `every_pay_period`) and are mapped to Spanish labels in the UI.
- Keep UI strings in one place in the frontend (e.g. `src/i18n/es.ts`) rather than scattered literals, so wording is easy to adjust. No i18n library needed (Spanish only).
- API error responses use stable English `code` values (e.g. `invite_expired`); the frontend maps them to Spanish messages.

## Local development
- **Python:** never use or modify the macOS system Python (`/usr/bin/python3`) or Homebrew's Python for this project. Use a `uv`-managed interpreter, pinned to **3.14** in `backend/.python-version` and `requires-python = "~=3.14.0"` in `pyproject.toml` (Vercel supports 3.12, 3.13 and 3.14). uv is configured with `python-preference = "only-managed"` (`~/.config/uv/uv.toml`), so it never picks up Homebrew or macOS Pythons. The project venv lives in `backend/.venv` (git-ignored). Never `sudo pip` or global `pip install`; use `uv add` / `uv sync` / `uv run`.
  - Exception: Claude may run the macOS system `python3` for throwaway helper scripts (e.g. editing text files) only if it conflicts with nothing: standard library only, no `pip install`, nothing written into the project's Python environment, and the script is never part of the project. If any of that doesn't hold, use a `uv`-managed interpreter or other tools instead.
- **Database:** `docker-compose.yml` at the repo root defines a `postgres` service (official `postgres` image, a named volume, port 5432, credentials from `.env`). Commands use Podman: `podman compose up -d`, `podman compose down`. Podman on macOS needs a running machine (`podman machine start`).
- **Migrations:** Alembic is the only way to change the schema. Develop against local Postgres; apply the same migrations to Neon with `DATABASE_URL=<neon url> uv run alembic upgrade head` (or as a deploy step). Never edit the Neon schema by hand.
- **Env vars:** `.env` (git-ignored) holds `DATABASE_URL` for local; `.env.example` is committed with placeholders. Production values live in Vercel.

## Current status and next step (keep this section updated)

**Done**
- Step 0: dev environment verified.
- Step 1a: repo created at `~/Dev/yg-finance` (on an external APFS SSD, via symlink), `.gitignore`, `.env` / `.env.example`, `docker-compose.yml` (Postgres 18, container `yg-finance-db`, volume `pgdata`), docs in place. No `backend/` or `frontend/` code yet.
- Step 1a.2: root `package.json` (pnpm workspace via `pnpm-workspace.yaml`, `concurrently`) as the repo task runner (scripts: `bootstrap`, `dev`, `dev:api`, `dev:web`, `db:up|down|logs|psql|migrate|revision`, `lint`, `format`, `test`, `build`). `pnpm db:up` verified (Postgres 18 healthy). Scripts for backend/frontend start working after 1b/1c. `dev:api` expects the FastAPI app at `backend/app/main.py`.
- `README.md` is a placeholder (title + folder list). This repo is part of the user's portfolio: write a proper showcase README with the user at the end of the project; don't add setup/script docs to it in the meantime.

**Next step: 1b — backend skeleton**
`backend/` with uv (`.python-version` 3.14, `requires-python = "~=3.14.0"`), FastAPI (`fastapi[standard]`, app at `app/main.py`), `pydantic-settings` reading `DATABASE_URL`, async SQLAlchemy engine, Alembic initialized (async env), ruff + pytest configured, and `GET /api/health` that checks the DB (`SELECT 1`). Routes live under `/api`.

**After that:** step 1d — UI design phase (see Build order; it must be finished and `docs/UI_DESIGN.md` approved by the user before 1c starts). Then step 1c (frontend: Vite + React + TS + Tailwind + PWA basics; `vite.config.ts` must proxy `/api` to `http://localhost:8000`; add `lint`/`format`/`test` scripts so the root scripts pick them up).

## Build order
0. Verify the dev environment (uv, uv-managed Python 3.14, Podman + compose provider, Node). Confirmed on the user's Mac (Apple silicon): uv 0.12, Podman 6.1 with Docker Compose v5 as compose provider, Node 24, Git 2.56.
1. Repo setup: monorepo (`/frontend` with Vite + Tailwind, `/backend` with uv), `docker-compose.yml` for local Postgres, Alembic, Vercel config.
   - **1d. UI design phase (before any frontend code; runs between 1b and 1c).** An extensive design pass, not a quick chat: the goal is that no UI question is left open when development starts. Work through it with the user topic by topic, propose options with visual mockups (e.g. HTML mockups or artifacts) where a picture helps, and record every decision in **`docs/UI_DESIGN.md`**, which becomes the source of truth for the UI the same way `DATA_MODEL.md` is for data. The user must approve the document before step 1c begins. It must cover:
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
2. Auth: invites, passkey registration/login, sessions, `current_user` dependency, recovery codes.
3. Payment methods, categories (seed list in DATA_MODEL §5.3).
4. Incomes, recurring expenses, installment plans.
5. Expenses (main entry screen, mobile-first), following `docs/UI_DESIGN.md`.
6. Forecast grid (DATA_MODEL §6.5). Built from the design agreed in step 1d (`docs/UI_DESIGN.md`); do a short review with the user before building in case anything changed.
7. Budgets per category.
8. Fuel tracking.

## Non-negotiable rules
- Money is `Decimal` / `NUMERIC(12,2)`, never `float`. Single currency MXN, no currency columns.
- Every query is scoped by `household_id`; `created_by_user_id` comes from the session, never from the request body.
- No hardcoded user IDs, names or emails in logic.
- Secrets only in environment variables (Vercel env / local `.env`, which is git-ignored).
- No public sign-up endpoint; registration requires a valid invite.
- UI text in Spanish, code in English (see Language rules).

## How to work with the user (important)
The user is an experienced **ASP.NET Web API / C# / React / Next.js** developer who is **new to Python** and wants to learn it through this project.
- Explain Python and FastAPI concepts by comparing them to their ASP.NET / C# equivalent.
- When introducing something new (a library, a pattern, syntax), add a short "In ASP.NET this would be…" note.
- Point out where Python differs in ways that could trip up a C# developer (e.g. no compile-time type checking, mutable default arguments, indentation is syntax, `None` vs `null`, packaging/virtual environments).
- Prefer explicit, readable code over clever Python idioms; use type hints everywhere.
- Keep steps small and explain *why*, so the user can follow and eventually do it alone.
- **Never commit without the user's review.** After making code or doc changes, stop, summarize what changed, and let the user review the diff; commit only once they approve. This applies especially to Python code, which the user is learning: point out the new Python concepts in the change so the review doubles as a lesson.
- React/TypeScript needs no hand-holding.

### Quick reference: ASP.NET → Python/FastAPI
| ASP.NET / C# | Python / FastAPI |
|---|---|
| Controller | `APIRouter` module |
| `[HttpGet("...")]` attributes | `@router.get("...")` decorators |
| Built-in DI, `[FromServices]` | `Depends(...)` |
| `[Authorize]` | a `current_user` dependency on the route/router |
| DTOs + DataAnnotations / FluentValidation | Pydantic models |
| Entity Framework Core, `DbContext` | SQLAlchemy 2.0, `AsyncSession` |
| EF migrations (`dotnet ef migrations add`) | Alembic (`alembic revision --autogenerate`) |
| `.csproj` + NuGet | `pyproject.toml` + `uv` |
| Kestrel | Uvicorn (local); Vercel Functions (prod) |
| Middleware pipeline | FastAPI/Starlette middleware |
| `appsettings.json` + `IOptions<T>` | `pydantic-settings` reading env vars |
| `async Task<T>` / `await` | `async def` / `await` |
| xUnit + `WebApplicationFactory` | pytest + `httpx.AsyncClient` |
| .NET SDK version pinned in `global.json` | Python version pinned in `.python-version` (uv) |
| `dotnet restore` / `bin`,`obj` | `uv sync` / `.venv` |
| Swagger / Swashbuckle | built-in OpenAPI at `/docs` |
