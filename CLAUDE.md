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
- Step 1a.2: root `package.json` (pnpm workspace via `pnpm-workspace.yaml`, `concurrently`) as the repo task runner. `pnpm db:up` verified (Postgres 18 healthy). Scripts for backend/frontend start working after 1b/1c. `dev:api` expects the FastAPI app at `backend/app/main.py`.
- Step 1b: backend skeleton in `backend/` (uv, Python 3.14). `app/config.py` (pydantic-settings, `get_settings()` cached, reads the repo-root `.env`, rewrites `postgresql://` to `postgresql+psycopg://`), `app/db.py` (async engine, `SessionLocal`, `Base` with a naming convention, `get_session` yield dependency), `app/api/router.py` (`/api` prefix) + `app/api/health.py` (`GET /api/health`, `SELECT 1`, 503 with `code: database_unavailable`), Alembic with async `env.py` (no migrations yet; new revisions are ruff-formatted by a post-write hook), ruff + pytest (`tests/conftest.py` gives an in-process `httpx.AsyncClient`; the health integration test needs local Postgres up). OpenAPI docs at `/api/docs`.
- `README.md` is a placeholder (title + folder list). This repo is part of the user's portfolio: write a proper showcase README with the user at the end of the project; don't add setup/script docs to it in the meantime.

**Next step: 1d — UI design phase**
Follow the `ui-design-phase` skill; work topic by topic with the user and record decisions in `docs/UI_DESIGN.md`. It must be finished and approved by the user before 1c starts.
- Progress (2026-12-08): §1 visual direction, §2 platforms/layout (icon variant B), §3 navigation and §4.1–4.6 (Inicio, Nuevo gasto, Gastos, card detail, Editar gasto, Pronóstico) are decided and committed. Mockups live in the "Finanzas YG — Visual direction" canvas artifact, one page per topic. Data-model changes made along the way: card cut-off rule (§6.1), 6-month minimum forecast range (§6.5), early installment payoff (§6.2).
- 2026-12-09: resumed without waiting for the partner's feedback; tweaks, if any, get collected at the end. §4.7 Ingresos and §4.8 Gastos fijos decided (incl. the "¿Cambió el monto?" dialog and card recurring items being monthly/one-time only).
- §4.9 Meses sin intereses decided (list with "Por pagar" summary, form, Liquidar sheet). The partner's feedback on everything so far will come in one batch; apply those changes first when it arrives.
- §4.10 Tarjetas decided (statement preview in the form, late-payment warning, archive instead of delete, blocked while the card still has active plans or recurring items).
- §4.11 Más (counts per row) and §4.12 Categorías (rename dialog, Editar mode to reorder/delete, no icons in v1: `categories.icon` dropped from DATA_MODEL) decided.
- §4.13 Mi cuenta decided: Hogar is a read-only section inside it (invites stay CLI-only, `/household` dropped), no sessions list in v1, 10 recovery codes. DATA_MODEL got recovery-code rules: HMAC-SHA256 with `AUTH_CODE_SECRET`, `created_at`, `reauth` challenge purpose.
- §4.14 Acceso decided (invite with name + passkey, login with one passkey button, recovery, 401 → login with notice, iPhone-only install screen; desktop = centered card). No draft saving on session expiry.
- iPad mini 8.3" added as a third device (both orientations): §2 now has a `tablet` breakpoint (600–1023 px: tab bar, 640 px column, forms as centered modals, Pronóstico opens as grid); landscape uses the `lg` layout; everything must work with touch and mouse.
- §4.15 Presupuestos (viewer sees only Tuyos + Ambos; form Yo · Ambos) and §4.16 Gasolina (one vehicle in v1, "Registrar también como gasto" on by default) decided. All §4 screens done.
- 2026-12-09 (end of session): paused. The user is reviewing everything and collecting the partner's feedback; on return, handle their questions/feedback first (apply changes to the doc and canvas), then continue.
- 2026-12-10: the user and their partner accepted §1–§4 with no changes. The design can still change after real use: update `docs/UI_DESIGN.md` and the canvas when it does.
- §5 Shared components decided and committed (sheet/modal/dialog rules, buttons, grouped-row fields, native date + custom month and day pickers, validation and API-code mapping, top-center toasts, lists, loading/empty/error). Mockup: canvas page "Componentes" (light and dark).
- §6 Data display conventions decided and committed: money and negatives, empty vs zero, 50% shares rounded per row (also in DATA_MODEL §6.3), fixed month-name table, quincena wording, text length limits (also in DATA_MODEL validation rules).
- §7 Interaction and feel decided and committed: motion table + reduced motion, swipe-to-delete details, sheet drag to dismiss, no haptics, large-title collapse, keyboard focus, no optimistic updates, "Sin conexión" bar, no service worker in v1.
- §8 Accessibility decided and committed: WCAG 2.2 AA in spirit, follows iPhone text size up to ~135%, semantic/ARIA rules, keyboard, per-step keyboard/text-size/theme checks, one VoiceOver pass after build step 6.
- §9 Copy and tone decided and committed: tú voice, copy patterns, glossary, enum labels, `es.ts` structure. Passkeys are called **"llave de acceso"** in the UI (matches iOS/macOS/Chrome); §4.13–4.14 and the canvas updated.
- Next: §10.

**After that:** step 1c (frontend: Vite + React + TS + Tailwind + PWA basics; `vite.config.ts` must proxy `/api` to `http://localhost:8000`; add `lint`/`format`/`test` scripts so the root scripts pick them up).

## Build order
0. Verify the dev environment (uv, uv-managed Python 3.14, Podman + compose provider, Node). Confirmed on the user's Mac (Apple silicon): uv 0.12, Podman 6.1 with Docker Compose v5 as compose provider, Node 24, Git 2.56.
1. Repo setup: monorepo (`/frontend` with Vite + Tailwind, `/backend` with uv), `docker-compose.yml` for local Postgres, Alembic, Vercel config.
   - **1d. UI design phase (before any frontend code; runs between 1b and 1c).** An extensive design pass with the user, topic by topic, with visual mockups where a picture helps; every decision is recorded in **`docs/UI_DESIGN.md`**, which becomes the source of truth for the UI the same way `DATA_MODEL.md` is for data. The user must approve the document before step 1c begins. The full checklist of what it must cover is in the `ui-design-phase` skill (`.claude/skills/ui-design-phase/SKILL.md`).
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
