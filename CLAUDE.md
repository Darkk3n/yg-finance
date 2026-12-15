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

## Current status and next step (keep this section updated)

**Done**
- Step 0: dev environment verified.
- Step 1a: repo created at `~/Dev/yg-finance` (on an external APFS SSD, via symlink), `.gitignore`, `.env` / `.env.example`, `docker-compose.yml` (Postgres 18, container `yg-finance-db`, volume `pgdata`), docs in place. No `backend/` or `frontend/` code yet.
- Step 1a.2: root `package.json` (pnpm workspace via `pnpm-workspace.yaml`, `concurrently`) as the repo task runner. `pnpm db:up` verified (Postgres 18 healthy). Scripts for backend/frontend start working after 1b/1c. `dev:api` expects the FastAPI app at `backend/app/main.py`.
- Step 1b: backend skeleton in `backend/` (uv, Python 3.14). `app/config.py` (pydantic-settings, `get_settings()` cached, reads the repo-root `.env`, rewrites `postgresql://` to `postgresql+psycopg://`), `app/db.py` (async engine, `SessionLocal`, `Base` with a naming convention, `get_session` yield dependency), `app/api/router.py` (`/api` prefix) + `app/api/health.py` (`GET /api/health`, `SELECT 1`, 503 with `code: database_unavailable`), Alembic with async `env.py` (no migrations yet; new revisions are ruff-formatted by a post-write hook), ruff + pytest (`tests/conftest.py` gives an in-process `httpx.AsyncClient`; the health integration test needs local Postgres up). OpenAPI docs at `/api/docs`.
- `README.md` is a placeholder (title + folder list). This repo is part of the user's portfolio: write a proper showcase README with the user at the end of the project; don't add setup/script docs to it in the meantime.
- Step 1d: UI design phase complete; `docs/UI_DESIGN.md` approved by the user on 2026-12-10 (§1–§4 also by the partner). Mockups in the "Finanzas YG — Visual direction" canvas artifact, one page per topic (incl. "Componentes"). Data-model changes made along the way: card cut-off rule (§6.1), 6-month minimum forecast range (§6.5), early installment payoff (§6.2), recovery-code rules (§4), `categories.icon` dropped, 50% share rounding (§6.3), text length limits. UI wording: passkeys are "llave de acceso". Frontend libraries are fixed in UI_DESIGN §10 (TanStack Router, TanStack Query, openapi-typescript + openapi-fetch, React Hook Form + Zod, Radix primitives, Sonner, Lucide).
- REST API conventions written in `docs/API.md` (pending the user's review).

**Step 1c — frontend setup (done)**
- Done (pending review): `frontend/` with Vite 8 + React 19 + TypeScript 6.0 (not 7: typescript-eslint doesn't support it yet) + Tailwind v4. Theme tokens from UI_DESIGN §1 in `src/index.css` (rem against a 17px root; iPhone/iPad follow the system text size via `src/lib/textSize.ts`, capped at 23px). TanStack Router (file routes in `src/routes/`, generated `src/routeTree.gen.ts` is committed) with the `_app` tab-shell layout (`src/components/AppShell.tsx`: tab bar below `lg`, sidebar from `lg`) and placeholder screens (Inicio, Gastos with typed `?group=`, Pronóstico, Más, Login). TanStack Query client in `src/main.tsx`. `src/i18n/es.ts`, `src/lib/format.ts` (+ Vitest tests). ESLint 9 (not 10: jsx-a11y doesn't support it yet) + Prettier. Static `public/manifest.webmanifest` (no icons yet). Scripts: `dev`, `build` (vite build, then `tsc -b`), `lint`, `format`, `test`; `vite.config.ts` proxies `/api` to `:8000`.
- App icons (variant B of the canvas "Ícono" page) in `frontend/public/`: `apple-touch-icon.png` 180, `icon-192.png`, `icon-512.png`, `icon-maskable-512.png` (glyph scaled to 80%), `favicon.svg` (rounded). "YG" is outlined from Inter ExtraBold (OFL), no font dependency. Sources in `frontend/icons/` (`icon.svg`, `maskable.svg`); the PNGs were rendered once with `@resvg/resvg-js` outside the project (not a dependency).
- Deferred to the build step that first needs them: openapi-typescript + openapi-fetch client (step 2), Radix, Sonner, React Hook Form + Zod.

**Next step: 2 — Auth**, in small reviewed pieces: 2a auth tables (models + first migration), 2b CLI script for household + invites, 2c error format + sessions + `current_user`, 2d passkeys (register with invite, login, logout), 2e recovery codes + reauth + `/api/me` (split: 2e.1 reauth + recovery codes + recover access; 2e.2 `GET`/`PATCH /api/me`, `/api/me/passkeys` list/add/rename/delete, household members), 2f frontend access screens (split: 2f.1 API client + session guard + toasts + login + logout; 2f.2 Aceptar invitación + new recovery codes screen + install screen; 2f.3 Recuperar acceso; 2f.4 Mi cuenta).
- 2a done and committed: `app/models/auth.py` (households, users, passkeys, auth_challenges, sessions, invites, recovery_codes; `ChallengePurpose` StrEnum → Postgres enum `challenge_purpose`), `app/models/__init__.py` imported by `alembic/env.py`. Migration `5a3ae5a76407` (downgrade also drops the enum type); applied locally, round-trip tested, `alembic check` clean. Alembic post-write hooks now run `ruff check --fix` and `ruff format`. `households.currency` dropped from DATA_MODEL (CLAUDE.md: no currency columns); `users.email` has a lowercase CHECK.
- 2c done and committed: `app/errors.py` (`ApiError(status, code, field=, details=)`, `ErrorResponse` / `ValidationErrorResponse`, handlers for ApiError, 422 → `{"code": "validation_error", "fields": [{field, code}]}` with Pydantic's error type as `code`, 404/405, 500 `internal_error`; `register_error_handlers` in `main.py`; `api_router` declares the 422 schema for OpenAPI). `app/security/sessions.py` (256-bit token, SHA-256 hash), `app/services/sessions.py` (create / find active with 60-day sliding expiry, extended at most once an hour / revoke; flush only). `app/api/deps.py`: cookie `__Host-yg_session` (HttpOnly, Secure, SameSite=Strict, Path=/, 60 days) with `set_session_cookie` / `clear_session_cookie`; dependencies `CurrentSession` / `CurrentUser` (401 `not_authenticated`; renews the cookie when the session slides). Tests: `test_errors.py`, `test_sessions.py`.
- 2d done and committed: dependency `webauthn` (py_webauthn 3). Migration `e71362d55b1d`: `auth_challenges.invite_id` (FK, cascade) + unique `challenge`. Settings `webauthn_origin` / `webauthn_rp_id` derived from `APP_URL`. `app/security/passkeys.py` (the only module importing py_webauthn; discoverable keys, user verification required; every failure → `PasskeyError`). `app/services/invites.py`: `find_usable_invite` (422 `invite_invalid` / 409 `invite_used` / 410 `invite_expired`) and `user_id_for_invite` (uuid5). `app/services/auth.py` (challenges stored then used once, committed as used before verifying; register-with-invite and login commit user/passkey/invite/session in one transaction; any failure → 422 `passkey_invalid`). `app/schemas/` (`common.RequestModel` with `extra="forbid"`, `auth.py` incl. a discriminated union on `purpose`). Routes: `GET /api/invites/{token}`, `POST /api/auth/challenges`, `POST /api/users`, `POST /api/sessions`, `DELETE /api/sessions/current`. `ErrorResponse` now has optional `fields` (ValidationErrorResponse removed). Tests: `tests/fake_authenticator.py` (software passkey, real verification), `test_auth_api.py`, `api_client` fixture in conftest. Rate limiting: table `auth_attempts` (migration `7a5c5165b6ee`), `app/services/rate_limits.py` (`check_and_record`: 20 requests per IP + action per 10 minutes, commits the attempt), `ClientIp` dependency in `app/api/deps.py` (X-Forwarded-For only with setting `TRUST_PROXY_HEADERS`, false by default; **set it to true in Vercel**), called at the start of the invite, challenge, register and login routes; `test_rate_limits.py`.
- 2e.1 done and committed: migration `f1aef2309bb0` adds `sessions.reauthenticated_at` (set when a session is created and by `POST /api/auth/reauth`; `POST /api/me/recovery-codes` needs it within 5 minutes, else `403 reauth_required`, and clears it). `app/security/codes.py`: `new_recovery_code` (31-symbol alphabet, `xxxx-xxxx`), `code_matches` (`hmac.compare_digest`). `app/services/recovery_codes.py` (count, replace set, find usable code, mark used). `app/services/auth.py`: `start_recovery` / `recover` (code used up only with the passkey, one transaction), `start_reauth` (allow-list of the user's passkeys) / `reauthenticate`, `generate_recovery_codes`. `RegisterChallengeCreate` takes `invite_token` or `email` + `recovery_code` (model validator). `OptionalSession` dependency. Routes: `POST /api/auth/reauth`, `POST /api/recoveries`, `GET`/`POST /api/me/recovery-codes`. Rate-limit action `recovery`. Tests: `tests/auth_helpers.py` (shared helpers), `invite_token` fixture moved to conftest, `test_recovery_api.py`, recovery-code tests in `test_codes.py`.
- 2e.2 done and committed: migration `e1a98cb10c95` adds `sessions.passkey_id` (FK, `ON DELETE SET NULL`; set at login/registration/recovery, and to the new passkey when one is added on this device; drives `is_current` = "Este dispositivo"). `create_session(..., passkey_id=)`; `_store_passkey` helper in `app/services/auth.py` plus `start_add_passkey` / `add_passkey` (a `register` challenge with no invite or code, signed in only; `RegisterChallengeCreate.flow` = `invite` | `recovery` | `add_passkey`). `app/schemas/common.UpdateModel` (PATCH base: explicit `null` → 422 `value_error`, handlers use `exclude_unset`). `app/schemas/me.py`, `app/schemas/household.py`, `app/services/account.py` (update me, list/rename/delete passkeys; delete locks the user's passkeys, `409 last_passkey`, other user's → 404), `app/services/households.py` (members + newest unused invite per not-yet-registered email). Routes: `GET`/`PATCH /api/me`, `GET`/`POST /api/me/passkeys`, `PATCH`/`DELETE /api/me/passkeys/{passkey_id}`, `GET /api/household` (`app/api/household.py`). No reauth for adding/deleting passkeys. `ana` fixture moved to conftest; `tests/test_me_api.py`. API.md and DATA_MODEL updated. Backend for step 2 complete; next: 2f frontend access screens.
- 2f.1 done and committed: deps `openapi-fetch`, `openapi-typescript` (dev; warns it wants TS 5, works with 6), `@simplewebauthn/browser`, `sonner`, `@radix-ui/react-alert-dialog`. `pnpm api:types` (root) runs `backend/app/openapi.py` (prints the schema, no server) and generates the committed `frontend/src/api/schema.gen.ts`; rerun after API changes. `src/api/client.ts` (`api` = openapi-fetch client, `unwrap` → data or `ApiError(status, code)` / `NetworkError`), `src/api/session.ts` (`sessionQuery` = `GET /api/me`, `logIn`, `logOut`), `src/lib/passkeys.ts`, `src/lib/redirect.ts` (`safeNextPath`, tested), `src/lib/notify.tsx` (headless Sonner toasts; `<Toaster>` in `__root.tsx`). Components: `PrimaryButton` (busy state), `Spinner`, `ConfirmDialog` (Radix AlertDialog, iOS alert style), `AuthLayout` + `AppHeader`, `icons/FaceIdIcon`. `_app` `beforeLoad` → `/login?next=` on 401; `main.tsx` Query/Mutation cache `onError`: a 401 while a session was cached → clear cache, `/login?next=…&expired=true` ("Tu sesión terminó"); queries don't retry 4xx. `/login` (redirects away if signed in), `/recover` placeholder, Más has "Cerrar sesión" with confirmation. Keyframes `fade-in` / `dialog-in` in `index.css`. Not yet tried with a real passkey (no registered user until 2f.2).
- 2f.2 done and committed: deps `react-hook-form`, `zod`, `@hookform/resolvers` (first form). `/invite/$token` (`src/routes/invite.$token.tsx`): invite query (read once, no refetch: it counts toward the rate limit and goes stale after registering) → form (RHF + Zod, `Tu nombre` max 30, read-only `Correo`) → `registerWithInvite` (`src/api/invites.ts`) → `generateRecoveryCodes` (`src/api/recoveryCodes.ts`, no second Face ID) → `RecoveryCodesView` → `InstallScreen` only in iPhone/iPad Safari not installed → Inicio. Steps are component state (codes never in the URL or the query cache). Invalid/used/expired invite → "Esta invitación ya no es válida…" + link to Iniciar sesión. New: `src/lib/device.ts` (`deviceLabel`, `shouldOfferInstall`, tested), `createPasskeyCredential` in `src/lib/passkeys.ts`, `FieldGroup` + `TextFieldRow` (grouped rows, errors under the card, `aria-invalid`/`aria-describedby`), `RecoveryCodesView` (copy, Web Share, "Ya los guardé" enables Listo; `useBlocker` asks "¿Ya guardaste tus códigos?" with Salir / Ver los códigos, plus the native beforeunload prompt; reused by Mi cuenta in 2f.4), `InstallScreen`, `ConfirmDialog.cancelLabel`, `AuthLayout.actions` optional.
- 2f.3 done and committed: `/recover` (`src/routes/recover.tsx`): Correo + Código (monospace; `src/lib/recoveryCode.ts` formats it while typing/pasting as `xxxx-xxxx`, 8 characters max, tested; fewer than 8 → "Escribe los 8 caracteres del código") → `recoverAccess` (`src/api/recoveries.ts`: register challenge with email + code → Face ID → `POST /api/recoveries`) → `InstallScreen` only in iPhone/iPad Safari not installed → Inicio with the toast "Te quedan <n> códigos". `invalid_recovery_code` (and `validation_error`) → one message under the card, "Correo o código incorrecto", both fields marked invalid, cleared on edit. `isPasskeyAlreadyOnDevice` in `src/lib/passkeys.ts` (`InvalidStateError`: this device already has one of the user's passkeys) → toast "Este dispositivo ya tiene tu llave de acceso. Entra con ella." Signed-in users are redirected to Inicio. **Deferred (user's decision):** the Inicio card "Te quedan pocos códigos de recuperación" (≤ 3 left, links to Mi cuenta) is added when Inicio is built.
- 2b done and committed: settings `AUTH_CODE_SECRET` (min 32 chars) and `APP_URL` (in `.env` / `.env.example`); `app/security/codes.py` (normalize + HMAC-SHA256 hash, invite tokens); `app/services/invites.py`; admin CLI `app/cli.py` (argparse) run as `pnpm cli create-household NAME | list-households | create-invite EMAIL [--household-id] [--days 7]`. Tests: `db_session` fixture in `tests/conftest.py` (each test runs in a transaction that is rolled back), `test_codes.py`, `test_invites.py`. The real household and invites are not created yet: the user runs the CLI when ready.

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
