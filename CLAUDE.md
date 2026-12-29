# CLAUDE.md — yg-finance ("Finanzas YG")

Repo/package name: `yg-finance`. User-facing app name (PWA manifest, page titles): **Finanzas YG**.

## What this is
A private expense tracker and pay-period forecast for 2 users (a couple), replacing a spreadsheet. Installable PWA on iPhone + web on desktop. Not public, never on the App Store.

**Read `docs/DATA_MODEL.md` before writing migrations, models, schemas or endpoints.** It is the source of truth for tables, rules and scope.
**Read `docs/API.md` before writing routers, Pydantic schemas or the frontend API client.** It is the source of truth for the REST conventions (URLs, methods, status codes, JSON format, error codes).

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

**React components are arrow functions** (`export const Screen = (...) => …`), enforced by ESLint (`react/function-component-definition`). In route files, define the component above `export const Route = createFileRoute(...)`: a `const` isn't hoisted. Plain helper functions may stay `function` declarations.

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

## Roadmap and status (keep this section updated)

The roadmap lives in **GitHub issues** (`Darkk3n/yg-finance`): one issue per build step, its pieces as sub-issues. Closed issues record what each piece did and its commits (`gh issue view <n>`); git history has the rest. This section keeps only where we are and what isn't obvious from the code.

**Now:** step 4 (#29). 4a–4e (#30–#34) done. **Next: 4f Gastos fijos screen (#35)**: build it from the 4e controls (see "Reuse" below; `Chips` and `CategoryRow` have no screen yet), then 4g Meses sin intereses screen (#36).

**Build order** (issue numbers)
0. Verify the dev environment (#1, done).
1. Repo setup, tooling and the UI design phase (#2). Done except **1e: Vercel config and first deploy (#7)**. The design phase (1d) produced `docs/UI_DESIGN.md`; the `ui-design-phase` skill holds its checklist.
2. Auth: invites, passkeys, sessions, recovery codes, access screens (#8, done).
3. Payment methods and categories (#22, done).
4. Incomes, recurring expenses, installment plans (#29).
5. Expenses, the main entry screen (#37).
6. Forecast grid (#38). Do a short design review with the user before building, in case anything changed.
7. Budgets per category (#39).
8. Fuel tracking (#40).

Deferred UI polish (sheet drag-to-dismiss and closing animation, compact title bar, pushed-screen slide): #41.

**Not obvious from the code**
- **Stubs waiting for later tables:** `active_charges` (blocks archiving a card) and `has_history` (blocks deleting a card) in `app/services/payment_methods.py` cover recurring expenses and installment plans; `has_history` still needs expenses (step 5). `budget_count` in `app/services/categories.py` waits for step 7.
- **Deploy (#7):** use Neon's pooled connection string; set `TRUST_PROXY_HEADERS=true` in Vercel (rate limits read X-Forwarded-For only then); never set `DEV_LOGIN` there (the app refuses to start with it unless `APP_URL` is localhost). The session cookie `__Host-yg_session` needs HTTPS, so phone testing waits for the deploy. Things to test on the iPhone are listed in #7.
- **Version pins:** TypeScript 6, not 7 (typescript-eslint doesn't support it yet); ESLint 9, not 10 (jsx-a11y). openapi-typescript warns it wants TS 5 but works.
- **Radix versions are pinned together:** `@radix-ui/react-alert-dialog` and `@radix-ui/react-dialog` must resolve to a single `react-dismissable-layer`. With two copies, closing a dialog and its sheet at once leaves the page ignoring taps. Update both at once and check `pnpm-lock.yaml`; after a change, restart Vite with `--force`.
- **Generated files are committed:** `frontend/src/api/schema.gen.ts` (rerun `pnpm api:types` after API changes) and `frontend/src/routeTree.gen.ts` (regenerated by `pnpm build` or `pnpm dev`).
- **Tests** use their own database, `<dev db>_test`, migrated with `upgrade head` at startup. A migration edited after it was applied must be downgraded and re-applied in both databases.
- **Local testing:** `DEV_LOGIN=true` in `.env` enables "Entrar sin llave de acceso (desarrollo)" on Iniciar sesión; create throwaway users with `pnpm cli dev-user EMAIL NAME`. The user often runs their own `pnpm dev`: check ports 5173/8000 before starting one, and don't sign in from their browser (it replaces their session).
- **Reuse before writing new:** backend `ApiError`, `RequestModel` / `UpdateModel` (`app/schemas/common.py`), `DomainMixin`, `commit_checking_name`, `app/services/recurrence_chains.py` (amount changes and history of incomes and recurring expenses), `app/periods.py` (months, paydays, today), `app/installments.py` (plan progress and which months charge, for the forecast too), `households.check_member` / `categories.check_category` / `payment_methods.find_card` (ids sent in a body); frontend `Sheet` (+ `useCardBackground`), `SegmentedControl`, `FieldGroup` / `TextFieldRow`, `AmountField`, `PickerRow` (base of `DayOfMonthRow`, `MonthRow`, `CategoryRow`), `Chips`, `NotesField`, `AmountChangeDialog`, `useFormSheet` (discard question, ⌘Enter), `src/lib/recurrence.ts` / `money.ts` / `months.ts`, `List` components (+ `CollapsedGroup`), `TextFieldDialog`, `ConfirmDialog`, `NoticeDialog`, `ReorderList`, `PrimaryButton`, `notify`, `errorMessage`.
- App icons were rendered once with `@resvg/resvg-js` outside the project (not a dependency); sources in `frontend/icons/`.
- The repo is public and part of the user's portfolio. `README.md` is the showcase (no setup or clone steps); polish it with the user at the end of the project.
- The repo lives at `~/Dev/yg-finance`, a symlink to an external APFS SSD.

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
- **Every change reaches `main` through a pull request the user reviews on GitHub.** `main` is protected (no direct pushes, admins included). For each piece: branch from an up-to-date `main` (e.g. `step-4b-incomes-api`), commit, push, and open a PR with `gh pr create` whose description summarizes the change, points out the new Python concepts (the review doubles as a lesson), and says `Closes #<sub-issue>`. Then stop. **Never merge a PR**: the user merges. After a merge, `git switch main && git pull` before the next branch. Update the "Now" line above in the same PR.
- React/TypeScript needs no hand-holding.
- **Python notes:** when a build step is finished, add every new Python topic it introduced (the language, the standard library, and any Python library or tool: FastAPI, Pydantic, SQLAlchemy, Alembic, pytest, uv, py_webauthn, …) to `notes/PYTHON_NOTES.md` (the user's study notes; git-excluded via `.git/info/exclude`, so never committed). Group by topic, not by date; update the step range in its header.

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
