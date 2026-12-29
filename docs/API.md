# API conventions — yg-finance ("Finanzas YG")

> Source of truth for how HTTP endpoints look. Read this, together with `DATA_MODEL.md`, before writing routers, Pydantic schemas or the frontend API client. `DATA_MODEL.md` says *what* the data and rules are; this file says *how* they are exposed.

## 1. Style

- **REST over JSON.** URLs name **resources** (nouns); HTTP methods say what happens to them. No verbs in paths (`/archive`, `/liquidate`): a business action is modeled as a change to a resource or as its own sub-resource (§4).
- Everything lives under **`/api`** (FastAPI `APIRouter(prefix="/api")`, already in `app/api/router.py`). No version prefix: the frontend and backend deploy together, so there is never an old client to keep working.
- One client (our frontend). The OpenAPI schema (`/api/openapi.json`, docs at `/api/docs`) is the contract: the frontend generates its TypeScript types from it (`openapi-typescript`, UI_DESIGN §10), so every route declares its request and response models.

> In ASP.NET this is a Web API with attribute routing, `[ApiController]`, DTOs and Swashbuckle. Same idea; FastAPI builds the OpenAPI document from the type hints.

## 2. URLs

- **Plural, kebab-case, English nouns:** `/api/expenses`, `/api/installment-plans`, `/api/payment-methods`, `/api/fuel-logs`.
- **Item:** `/api/<collection>/{id}`; ids are UUID strings.
- **Sub-resources** only one level deep, for things that belong to one parent and have no meaning alone: `/api/installment-plans/{id}/payoff`, `/api/incomes/{id}/amount-changes`.
- **The signed-in user** is `/api/me` (and `/api/me/passkeys`, `/api/me/recovery-codes`), never `/api/users/{id}` with the caller's own id. Likewise **their household** is `/api/household` (singular, no id: a user belongs to exactly one).
- **Query parameters:** `snake_case`. Filters by name (`?group=cash`, `?payment_method_id=…`); months as `YYYY-MM` (`?from=2026-12&to=2027-06`); a quincena as `period_month=2026-12&period_half=1`.

## 3. Methods and status codes

| Method | Use | Success | Body returned |
|---|---|---|---|
| `GET` collection | List | `200` | `{"items": [...]}` (plus `next_cursor` when paginated) |
| `GET` item | Read one | `200` | The resource |
| `POST` collection | Create | `201` | The created resource |
| `PATCH` item | Partial update (only the fields sent change) | `200` | The updated resource |
| `PUT` sub-resource | Set a singleton sub-resource (create or replace), idempotent | `200` | The parent resource, updated |
| `DELETE` | Delete (soft delete, DATA_MODEL §2) or remove a sub-resource | `204` | None |

- **`PATCH`, not `PUT`, for edits:** forms send only what changed. The Pydantic update model (base `UpdateModel` in `app/schemas/common.py`) has every field optional, and the handler applies only fields that were actually sent (`model.model_dump(exclude_unset=True)`). An explicit `null` is a `422` (`value_error`) unless that field can really be cleared. `PATCH` with `{}` changes nothing and returns the resource.
- **Lists always use the `{"items": [...]}` envelope**, even when small, so pagination can be added without breaking the shape.
- **Pagination** (only where lists grow without bound, e.g. a card's expense history): cursor based, `?limit=50&cursor=<opaque>`, response `{"items": [...], "next_cursor": "..." | null}`.
- A deleted (soft-deleted) resource answers `404` afterwards.

> FastAPI: `@router.post("", status_code=201, response_model=ExpenseRead)`. In ASP.NET you would return `CreatedAtAction(...)` / `NoContent()`.

## 4. Business actions as resources

Every action of the UI maps onto a resource change:

| UI action | Request | Notes |
|---|---|---|
| Liquidar a compra a meses | `PUT /api/installment-plans/{id}/payoff` `{"month": "2027-03", "amount": "12450.00"}` | Sets `paid_off_month` + `payoff_amount_override` (DATA_MODEL §5 rules) and returns the plan; again replaces both. A month outside the plan is `422` field `month` code `out_of_range`. |
| Compras a meses | `GET /api/installment-plans` → `{"items": [{"id", "name", "responsible_user_id", "payment_method_id", "category_id", "category_name", "total_amount", "installment_count", "installment_amount", "first_charge_month", "paid_off_month", "payoff_amount", "notes", "created_at", "created_by_user_id", "last_month", "charges_done", "remaining_count", "remaining_amount", "next_charge_month", "is_ended"}], "summary": {"remaining_amount", "monthly_amount", "active_count", "monthly_by_card": [{"payment_method_id", "monthly_amount"}]}}` | By card (`pay_half`, then name), then plan name; finished ones included (`is_ended`: the last charge, or the payoff, has been paid). The fields from `last_month` on are calculated (DATA_MODEL §6.4). `summary` is the screen's totals, in full amounts: `monthly_amount` adds the installments charged this month, without payoffs. `POST` needs everything except `category_id` and `notes` (`responsible_user_id: null` = "Ambos"); 1 to 120 installments, first charge from 2000 to 2100. `PATCH` accepts `null` for `responsible_user_id`, `category_id` and `notes`; an edit that leaves the payoff month outside the plan is `422` code `payoff_outside_plan`. An archived card can't be chosen, nor charged again by an ended plan: `422` field `payment_method_id` code `archived`. |
| Eliminar compra a meses | `DELETE /api/installment-plans/{id}` | Soft delete, for a plan entered by mistake. A paid-off plan is kept: `409 installment_plan_paid_off` (undo the payoff first). |
| Deshacer liquidación | `DELETE /api/installment-plans/{id}/payoff` | Clears `paid_off_month` and the amount; `204`, also when there was nothing to undo. If the plan would charge an archived card again (also possible with a later `PUT`): `409 payment_method_archived`. |
| Archivar / reactivar tarjeta | `PATCH /api/payment-methods/{id}` `{"is_active": false \| true}` | Archiving is blocked while the card still charges something: `409 payment_method_in_use`. |
| Tarjetas | `GET /api/payment-methods` → `{"items": [{"id", "name", "kind", "pay_half", "statement_cut_day", "due_day", "is_active", "can_delete"}]}` | Archived cards included; ordered by `pay_half`, then name ignoring case. `POST` needs every field except `is_active` / `can_delete`. A name used by another card of the household, ignoring case: `409 payment_method_name_taken` with `field: "name"`. |
| Eliminar tarjeta | `DELETE /api/payment-methods/{id}` | Soft delete, only for a card added by mistake: once anything was recorded on it, `409 payment_method_has_history` (archive it instead). `can_delete` tells the UI whether to offer it. |
| Ingresos | `GET /api/incomes` → `{"items": [{"id", "user_id", "name", "amount", "recurrence", "pay_half", "start_month", "end_month", "notes", "replaces_id", "is_ended"}]}` | The newest row of each income (rows replaced by an amount change are its history, not listed), ended ones included, by name. `is_ended`: `end_month` is before this month in the household's time zone ("Terminados"). `POST` needs `user_id` (someone in the household, else `422` field `user_id` code `not_in_household`), `name`, `amount`, `recurrence`, `start_month`; `pay_half` is required for `monthly` / `one_time` (`422` field `pay_half` code `missing`) and dropped for `every_pay_period`; for `one_time`, `end_month` is set to `start_month`; `end_month` before `start_month` is `422` code `end_before_start`. `PATCH` follows the same rules on the resulting row; `pay_half`, `end_month` and `notes` accept `null` to clear them. |
| Eliminar ingreso | `DELETE /api/incomes/{id}` | Soft deletes the income with its whole history (an entry made by mistake; to stop an income, set `end_month`). |
| "¿Cambió el monto?" → Cambiar desde | `POST /api/incomes/{id}/amount-changes` `{"amount": "19500.00", "effective_month": "2027-01"}` | Closes the old row (`end_month` = the month before) and creates the new one with `replaces_id` and the old row's end; returns the new row (`201`). `effective_month` must be after the row's first month and not after its last (`422` field `effective_month` code `out_of_range`; a one-time item can't change). Rows already replaced are read-only: `PATCH`, `DELETE` and `amount-changes` on them answer `409 income_superseded` (`recurring_expense_superseded` for recurring expenses). Same for `/api/recurring-expenses/{id}/amount-changes` and `/api/budgets/{id}/amount-changes`. |
| "¿Cambió el monto?" → Corregir | `PATCH /api/incomes/{id}` `{"amount": "19500.00"}` | A plain correction, in place. |
| Historial of an item | `GET /api/incomes/{id}/history`, `GET /api/recurring-expenses/{id}/history` | Earlier rows linked by `replaces_id`, newest first, as `{"items": [...]}` of the same shape as the list. |
| Gastos fijos | `GET /api/recurring-expenses` → `{"items": [{"id", "name", "amount", "responsible_user_id", "category_id", "category_name", "payment_method_id", "recurrence", "pay_half", "start_month", "end_month", "covers_category_id", "covers_category_name", "notes", "replaces_id", "is_ended"}]}` | Listed like Ingresos, with the same rules for `pay_half`, `end_month` and `PATCH`. `POST` needs `name`, `amount`, `recurrence`, `start_month` and `responsible_user_id` (`null` = "Ambos", but it must be sent). The category names come along because a deleted category is no longer in `GET /api/categories`. `PATCH` accepts `null` for `responsible_user_id`, `category_id`, `payment_method_id` (= "Efectivo / débito"), `pay_half`, `end_month`, `covers_category_id` and `notes`. |
| Gasto fijo with a card | `POST` / `PATCH` with `payment_method_id` | `pay_half` is copied from the card when the card is chosen; one sent by the client is ignored. `every_pay_period` is `422` field `recurrence` code `not_allowed_with_card`. An archived card can't be chosen, nor an ended item on one made active again: `422` field `payment_method_id` code `archived`. |
| Fondo apartado | `POST` / `PATCH` with `covers_category_id` | Cash/debit only: sent for an item with a card, `422` field `covers_category_id` code `not_allowed_with_card`; moving a fund to a card clears it. |
| Eliminar gasto fijo | `DELETE /api/recurring-expenses/{id}` | Soft deletes it with its whole history, like an income. |
| Categorías | `GET /api/categories` → `{"items": [{"id", "name", "covered_by"}]}` | In the household's order (`sort_order`, used by every picker). `covered_by`: the name of the set-aside fund that covers it, or `null`. `POST` `{"name"}` adds one at the end. A name already used, ignoring case: `409 category_name_taken` with `field: "name"`. |
| Reorder categories | `PUT /api/categories/order` `{"ids": ["…", "…"]}` → the list in the new order | The order is a resource of its own. `ids` must hold every category of the household exactly once; otherwise (e.g. the other person added or deleted one meanwhile) `409 category_order_outdated`, and the UI reloads the list. |
| Rename / delete category | `PATCH` `{"name"}` / `DELETE /api/categories/{id}` | Delete is a soft delete, blocked while a fund covers it or a budget uses it: `409 category_in_use` with `details` `{"funds": ["Comida y Despensa"], "budgets": 0}`. |
| Who is signed in | `GET /api/me` → `{"id", "display_name", "email"}` | The frontend calls it at startup; `401` means show Entrar. |
| Change my name | `PATCH /api/me` `{"display_name": "…"}` | The email can't change (it is the passkeys' user name). |
| List my llaves de acceso | `GET /api/me/passkeys` → `{"items": [{"id", "device_label", "created_at", "last_used_at", "is_current"}]}` | `is_current`: the passkey this session signed in with ("Este dispositivo"); after adding one on this device, the new one. |
| Rename / delete a llave de acceso | `PATCH /api/me/passkeys/{id}` `{"device_label": "…"}` / `DELETE` | Deleting the last one: `409 last_passkey`. Sessions that signed in with a deleted passkey stay valid. Another user's passkey: `404`. |
| Mi cuenta › Hogar | `GET /api/household` → `{"id", "name", "members": [{"id", "display_name", "email"}], "pending_invites": [{"email", "expires_at"}]}` | `pending_invites`: unused invites (expired ones included, the UI shows "Invitación vencida"), only the newest per email, none for an email that already registered. Read-only: invites are created by the CLI. |
| Generate new recovery codes | `POST /api/me/recovery-codes` → `201` `{"codes": ["abcd-2345", …]}` | Needs a passkey check in the last 5 minutes (sign-in or `reauth`; else `403 reauth_required`), used up by this call; replaces the old set; the response is the only time the codes are returned. `GET` returns only the count left: `{"remaining": 9}`. |

**Auth flows** (two steps each, because WebAuthn needs a server challenge first):

| Flow | Step 1 | Step 2 |
|---|---|---|
| Check an invite | `GET /api/invites/{token}` → household name, email | — |
| Register with an invite | `POST /api/auth/challenges` `{"purpose": "register", "invite_token": "…"}` → WebAuthn options | `POST /api/users` `{"invite_token", "display_name", "device_label"?, "credential"}` → `201` with the user, session cookie set |
| Log in | `POST /api/auth/challenges` `{"purpose": "login"}` | `POST /api/sessions` `{"credential"}` → `201` with the user, session cookie set |
| Log out | — | `DELETE /api/sessions/current` → `204`, cookie cleared |
| Add a llave de acceso | `POST /api/auth/challenges` `{"purpose": "register"}` (signed in, no other fields) | `POST /api/me/passkeys` `{"credential", "device_label"?}` → `201` with the passkey |
| Recover access | `POST /api/auth/challenges` `{"purpose": "register", "email", "recovery_code"}` | `POST /api/recoveries` `{"email", "recovery_code", "device_label"?, "credential"}` → `201` with the user plus `recovery_codes_remaining`, session cookie set |
| Re-authenticate | `POST /api/auth/challenges` `{"purpose": "reauth"}` (signed in) | `POST /api/auth/reauth` `{"credential"}` → `204`; the proof (`sessions.reauthenticated_at`) lasts 5 minutes |

- `POST /api/auth/challenges` answers `201` with `{"options": {...}}`: the WebAuthn options JSON for `@simplewebauthn/browser` (`startRegistration` / `startAuthentication`). `credential` in step 2 is the JSON those functions return.
- A `register` challenge takes `invite_token`, or `email` + `recovery_code`, or none of them (one more passkey for the signed-in user; `401` without a session). Any other mix is a `422 validation_error`.
- The "user" returned by `POST /api/users` and `POST /api/sessions` is `{"id", "display_name", "email"}`.
- `device_label` ("iPhone", "Mac") is detected by the frontend (it can tell an iPad from a Mac, the server can't); optional, 40 characters max.
- Each challenge is valid for one attempt within 5 minutes. Any failure in step 2 (unknown, used or expired challenge, wrong origin, bad signature, unknown passkey) is one code, `422 passkey_invalid`, shown as the generic "try again" toast.

**Local development only:** with the setting `DEV_LOGIN=true` (refused unless `APP_URL` is localhost), `POST /api/dev/sessions` `{"email"}` → `201` with the user and the session cookie, no passkey. It is not in the OpenAPI schema, and with the setting off it answers `404 not_found` like an unknown URL.

## 5. Read models (screens that need computed data)

Money math happens on the server (UI_DESIGN §6), so screens that show totals read **computed resources**, not raw rows:

| Resource | Used by |
|---|---|
| `GET /api/forecast/grid?from=YYYY-MM&to=YYYY-MM&user_id=…` | Pronóstico (DATA_MODEL §6.5) |
| `GET /api/summary` | Inicio (current and next quincena of the signed-in user, latest expenses, warnings) |
| `GET /api/payment-methods/next-payments` | Gastos › Tarjetas (each card's next payment period and total) |
| `GET /api/budgets?month=YYYY-MM` | Presupuestos (each budget with spent / remaining / %) |
| `GET /api/fuel-logs/summary` | Gasolina › Resumen |

Exact shapes are defined in the build step that needs them; these names are the pattern.

## 6. JSON format

- **Field names in `snake_case`** (Python's convention; the generated TypeScript types use the same names, so no mapping layer).
- **Money: decimal strings** with two decimals, `"1234.56"`, both ways. Never JSON numbers (they become floats in JavaScript). Pydantic v2 already serializes `Decimal` as a string.
- **Dates:** `"YYYY-MM-DD"`. **Months:** `"YYYY-MM"` in the API (stored as the first day of the month, DATA_MODEL §2.1). **Timestamps:** ISO 8601 in UTC with `Z` (`"2026-12-06T22:05:00Z"`); the frontend converts to `America/Mexico_City`.
- **Business dates are calendar dates, never timestamps.** When a purchase was made (`expenses.spent_on`), a fill-up (`fuel_logs.filled_on`) and every month column are Postgres `DATE` values: the day the user picked in Mexico, stored and returned exactly as picked, with no time and no time-zone conversion. A purchase on 6 Dec at 11 p.m. is `"2026-12-06"` everywhere. Defaults that depend on "today" (the Fecha field, the current quincena) are computed in the household time zone (`America/Mexico_City`), never from UTC.
- **Timestamps are only for audit and auth** (`created_at`, `updated_at`, `last_used_at`, session expiry). They are `TIMESTAMPTZ`, an absolute instant; UTC in the API is just how that instant is written, and the UI always shows it in Mexico City time ("6 dic, 11:05 p.m.").
- **A quincena:** `{"period_month": "2026-12", "period_half": 1}`.
- **Enums:** the English values of DATA_MODEL §3 (`"every_pay_period"`, `"credit_card"`).
- **Nullable fields are always present**, with `null` when empty (`"responsible_user_id": null` means "Ambos"); never omitted from responses.
- **IDs:** UUID strings. The **client generates the id only for expenses** (DATA_MODEL §2): `POST /api/expenses` with `"id"` in the body; repeating the same request (a retry) returns `200` with the existing expense instead of creating a duplicate.
- **Never accepted from the body:** `household_id`, `created_by_user_id`, `created_at`, `updated_at`, `deleted_at`, and `id` (except expenses). They come from the session or the server. Request models use `extra="forbid"`, so unknown fields are a `422`.

## 7. Errors

Every error has the same body:

```json
{ "code": "payment_method_in_use", "details": { "items": ["Refrigerador (4 de 12)", "Seguro (mensual)"] } }
```

- `code`: stable English snake_case; the frontend maps it to Spanish (UI_DESIGN §5). `details` is optional and only carries data the UI needs to build its message.
- **Validation errors** (`422`) use the same shape with a list of fields: `{"code": "validation_error", "fields": [{"field": "amount", "code": "greater_than"}]}`. FastAPI's default 422 body is replaced by an exception handler that produces this format. Each field `code` is Pydantic's error type (`missing`, `string_too_short`, `string_too_long`, `greater_than`, `extra_forbidden`, …); `field` is a dotted path (`items.0.name`) and is left out when the error is about the whole body.
- All errors share one schema in OpenAPI, `ErrorResponse` (`code`, plus optional `field`, `details`, `fields`); keys without a value are left out.

| Status | When | Example codes |
|---|---|---|
| `401` | No valid session | `not_authenticated` |
| `404` | Not found, deleted, **or in another household** (never reveal that it exists) | `not_found` |
| `409` | A business rule blocks the change | `payment_method_in_use`, `payment_method_has_history`, `category_in_use`, `category_order_outdated`, `income_superseded`, `recurring_expense_superseded`, `installment_plan_paid_off`, `payment_method_archived`, `last_passkey`, `payment_method_name_taken`, `category_name_taken`, `budget_exists`, `invite_used` |
| `403` | Needs a fresh passkey check | `reauth_required` |
| `410` | Expired invite | `invite_expired` |
| `422` | Invalid input (shape, lengths, ranges, cross-field rules) | `validation_error`, `odometer_not_increasing`, `invalid_recovery_code`, `invite_invalid`, `passkey_invalid` |
| `429` | Rate limit on auth endpoints | `rate_limited` |
| `500` | Unexpected error (logged; never leaks details) | `internal_error` |
| `503` | Database unreachable | `database_unavailable` |

- Rules a service checks against stored data (e.g. a person, card or category in the body that isn't in the household or was deleted, an amount-change month out of range) answer `422 validation_error` in the same `fields` shape as Pydantic's, with their own field `code` (`not_in_household`, `out_of_range`, `end_before_start`, `not_allowed_with_card`, `archived`, `payoff_outside_plan`).
- Name conflicts and other field-level business errors add `"field"` to the body (`{"code": "category_name_taken", "field": "name"}`) so the form can show the message under the field.
- `403` is used only for `reauth_required` (signed in, but the action needs a fresh passkey check). There are no roles, and other households' data is answered with `404`.

> FastAPI: raise a custom `ApiError(status, code, details)` exception and register one handler that turns it into this JSON; the ASP.NET equivalent is an exception filter or `ProblemDetails` middleware.

## 8. Security rules for every endpoint

- Every router except health and the auth endpoints that start a session depends on **`current_user`** (DATA_MODEL §4), the FastAPI version of `[Authorize]`.
- **Every query filters by the caller's `household_id`**; a test per resource proves another household's id answers `404`.
- Session cookie: `HttpOnly`, `Secure`, `SameSite=Strict` (CLAUDE.md). Mutating requests must be `Content-Type: application/json`, which together with `SameSite=Strict` blocks cross-site form posts (no separate CSRF token).
- Rate limits on login, registration and recovery (DATA_MODEL §4).

## 9. Code layout (backend)

- `app/api/<resource>.py`: one `APIRouter` per resource (`expenses.py`, `installment_plans.py`), included in `app/api/router.py`. Thin: parse, call a service, return.
- `app/schemas/<resource>.py`: Pydantic models named **`<Thing>Create`**, **`<Thing>Update`** (all optional) and **`<Thing>Read`** (response).
- `app/services/<resource>.py`: business rules and queries (amount changes, payoff, forecast math); unit-tested without HTTP.
- `app/models/`: SQLAlchemy models.
- Each route declares `response_model`, `status_code` and its error responses (`responses={409: {"model": ErrorResponse}}`), so the OpenAPI schema and the generated frontend types are complete.

> ASP.NET mapping: router = controller, schemas = DTOs, services = application services injected with `Depends(...)` instead of the DI container.
