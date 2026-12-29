# Data Model — yg-finance ("Finanzas YG")

> Source of truth for the database schema. Read this before creating migrations, models (SQLAlchemy/SQLModel), Pydantic schemas or API endpoints.

## 1. Context

- **Users:** exactly 2 people (a couple) in one shared household. Both see **all** data.
- **Cards and accounts are shared** (no owner). What matters per record is **who entered it** (`created_by_user_id`) and **who it's for / who pays it** (`responsible_user_id`), which can differ: one person may log a purchase the other will pay.
- **Stack:** React + Vite PWA → FastAPI (Python) on Vercel Functions → Postgres on Neon.
- **Auth:** passkeys (WebAuthn, Face ID) via `py_webauthn`; session cookie (`HttpOnly`, `Secure`, `SameSite=Strict`). No public sign-up.
- **Origin:** replaces the `Deudas` sheet of the spreadsheet `GASTOS GAR.xlsx` (see §7).
- **Language:** all identifiers (tables, columns, enums, API fields) are English. User-facing data and labels are Spanish (see seeds in §5.3).
- **Environments:** local Postgres in a container (Podman + `docker-compose.yml`) for development; Neon in production. The schema reaches both only through Alembic migrations.
- **v1 is online-only.** Offline support may come later (see §8), so some choices here prepare for it.

## 2. Conventions (apply to every table)

| Rule | Detail |
|---|---|
| Primary keys | `id UUID`. For `expenses`, the **client generates** the UUID (future offline sync, idempotent retries). Other tables may default to `gen_random_uuid()`. |
| Money | `NUMERIC(12,2)`, currency is always MXN. Python side uses `Decimal`. **Never** `float`. |
| Timestamps | `TIMESTAMPTZ`, stored in UTC. |
| Household time zone | `America/Mexico_City`. Use it for anything that depends on "today" or on which pay period a date belongs to. |
| Audit columns | Domain tables have `created_at`, `updated_at`, `created_by_user_id`. `created_by_user_id` is set by the server from the session, never from the request body. |
| Responsibility | `expenses`, `installment_plans` and `recurring_expenses` have `responsible_user_id`: the person the expense is for and who pays it. `NULL` = shared by both. The UI defaults it to the current user but lets them pick the other person or "Both". |
| Deletes | Domain tables use soft delete: `deleted_at TIMESTAMPTZ NULL`. Queries filter `deleted_at IS NULL`. |
| Scoping | Every domain table has `household_id`, and every query filters by the current user's household. |
| Naming | `snake_case`, plural table names, FK columns end in `_id`. |

### 2.1 Pay periods (core concept)

Income arrives twice a month, so everything is planned per **pay period** ("quincena").

- A pay period is identified by `(period_month DATE, period_half SMALLINT)`.
  - `period_month` = first day of the month (e.g. `2027-01-01`).
  - `period_half` = `1` (payday on the **15th**) or `2` (payday on the **last day of the month**; the sheet labels it "30").
- **Payday date** of a period: half 1 → day 15; half 2 → last day of that month.
- Columns that hold a month (`start_month`, `end_month`, `first_charge_month`, …) always store the **first day of the month**. Add a `CHECK (EXTRACT(DAY FROM col) = 1)`.

## 3. Enums

```sql
CREATE TYPE payment_method_kind AS ENUM ('credit_card', 'store_card');   -- cards only; cash/debit is not a payment method (§5.0)
CREATE TYPE recurrence_kind     AS ENUM ('every_pay_period', 'monthly', 'one_time');
CREATE TYPE challenge_purpose   AS ENUM ('register', 'login', 'reauth');   -- reauth: fresh passkey check inside a session (e.g. before new recovery codes)
```

Enum values are English in code and DB; the UI shows Spanish labels (e.g. `every_pay_period` → "Cada quincena", `monthly` → "Mensual", `one_time` → "Una sola vez").

- `every_pay_period`: charged/received in **both** halves of each month (e.g. salary; "Luz" 150 each quincena).
- `monthly`: once a month, in the half given by `pay_half` (e.g. streaming subscriptions).
- `one_time`: a single occurrence in `(start_month, pay_half)` (e.g. aguinaldo).

## 4. Auth tables

```sql
CREATE TABLE households (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        TEXT NOT NULL,
    timezone    TEXT NOT NULL DEFAULT 'America/Mexico_City',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE users (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id  UUID NOT NULL REFERENCES households(id),
    display_name  TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE CHECK (email = lower(email)),  -- lowercase, used as WebAuthn user name
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE passkeys (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    credential_id  BYTEA NOT NULL UNIQUE,
    public_key     BYTEA NOT NULL,
    sign_count     BIGINT NOT NULL DEFAULT 0,
    transports     TEXT[] NOT NULL DEFAULT '{}',
    device_label   TEXT,                          -- e.g. "iPhone", "MacBook"
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_used_at   TIMESTAMPTZ
);

-- Stored in the DB because serverless functions keep no memory between requests.
CREATE TABLE auth_challenges (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID REFERENCES users(id) ON DELETE CASCADE,   -- NULL allowed for login before user is known
    challenge   BYTEA NOT NULL UNIQUE,                         -- step 2 finds the row by the challenge the browser signed
    invite_id   UUID REFERENCES invites(id) ON DELETE CASCADE, -- register with an invite: the invite it was issued for
    purpose     challenge_purpose NOT NULL,
    expires_at  TIMESTAMPTZ NOT NULL,                          -- now() + 5 minutes
    used_at     TIMESTAMPTZ
);

CREATE TABLE sessions (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash    BYTEA NOT NULL UNIQUE,           -- SHA-256 of the cookie token; never store the raw token
    passkey_id    UUID REFERENCES passkeys(id) ON DELETE SET NULL,  -- passkey it signed in with ("Este dispositivo"); the one added on this device replaces it
    user_agent    TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at    TIMESTAMPTZ NOT NULL,            -- 60 days, sliding
    revoked_at    TIMESTAMPTZ,
    reauthenticated_at TIMESTAMPTZ                 -- last passkey check (login, registration, reauth); see Auth rules
);

-- The only way to register. Single use. Sign-up endpoint rejects anything else.
CREATE TABLE invites (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id  UUID NOT NULL REFERENCES households(id),
    email         TEXT NOT NULL,
    code_hash     BYTEA NOT NULL UNIQUE,         -- HMAC-SHA256 with the server secret (see Auth rules)
    expires_at    TIMESTAMPTZ NOT NULL,
    used_at       TIMESTAMPTZ,
    used_by_user_id UUID REFERENCES users(id)
);

-- Rate limiting (serverless functions share no memory, so attempts are rows). Rows older than a day are deleted as new ones arrive.
CREATE TABLE auth_attempts (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    action      TEXT NOT NULL,                   -- 'login', 'register', 'recovery'
    client_ip   TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_auth_attempts_action_client_ip_created_at ON auth_attempts (action, client_ip, created_at);

CREATE TABLE recovery_codes (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    code_hash  BYTEA NOT NULL,                  -- HMAC-SHA256 with the server secret (see Auth rules)
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    used_at    TIMESTAMPTZ
);
```

**Auth rules**
- The household and its invites are created by the admin CLI (`pnpm cli create-household`, `pnpm cli create-invite EMAIL`), never by an endpoint. Users are created when they accept an invite (register a passkey). Invites expire after 7 days by default (`--days`); the invite token is 32 random lowercase hex characters, shown once by the CLI as the link `<APP_URL>/invite/<token>`, and only its HMAC is stored.
- **Registering with an invite:** the new user's id is `uuid5(<fixed namespace>, invite.id)`. It doubles as the WebAuthn user handle, which the browser needs before the user exists; being derived, it is the same on every attempt, so a retried registration replaces the passkey on the device instead of leaving an orphan. The register challenge stores `invite_id`, and registration checks it matches the invite in the request.
- Every protected route depends on a FastAPI `current_user` dependency (valid, non-revoked, non-expired session) → otherwise `401`.
- **Passkeys in Mi cuenta:** a signed-in user can add more (a `register` challenge with no invite or code, issued for their user id, excluding their existing credentials), rename and delete them. The last one can't be deleted (`409 last_passkey`); the check locks the user's passkey rows so two simultaneous deletes can't remove both. Deleting a passkey doesn't end sessions that signed in with it.
- Rate-limit the login, register and recovery endpoints: at most 20 requests per client IP and action in a sliding 10 minutes (every request counts, failed or not; a login is 2 requests), else `429 rate_limited`. Register covers the invite check, the register challenge and `POST /api/users`. The client IP comes from `X-Forwarded-For` only when `TRUST_PROXY_HEADERS=true` (set it on Vercel, which sets that header itself).
- **Recovery codes:** 10 per user, generated with `secrets` (never `random`): 8 characters from lowercase letters and digits without look-alikes (`0 o 1 l i`), shown as `xxxx-xxxx`. Shown once; only `code_hash` is stored. Generating a new set deletes the old rows and requires a fresh passkey check: `sessions.reauthenticated_at` within the last 5 minutes, else `403 reauth_required`. Creating a session (login, registration, recovery) sets it, so the first set right after registering needs no second Face ID prompt; a `reauth` challenge sets it again later. Generating a set clears it (one set per check).
- **Code hashing:** `recovery_codes.code_hash` and `invites.code_hash` are HMAC-SHA256 of the normalized code (lowercase, dashes and spaces removed) keyed with `AUTH_CODE_SECRET` (env var; Vercel + local `.env`, never in the DB). A leaked database alone can't be brute-forced offline. Compare with `hmac.compare_digest`.
- **Using a recovery code** consumes it only when the new passkey is registered: the code is checked, a `register` challenge is issued for that user, and on successful registration one transaction marks the code used, stores the passkey and creates the session. Wrong email or code returns one generic error (`invalid_recovery_code`).

## 5. Domain tables

```sql
CREATE TABLE payment_methods (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id       UUID NOT NULL REFERENCES households(id),
    name               TEXT NOT NULL,                 -- "BBVA", "Banamex", "Liverpool", "Sears"
    kind               payment_method_kind NOT NULL,
    pay_half           SMALLINT NOT NULL CHECK (pay_half IN (1, 2)),   -- fixed quincena in which this card is always paid
    statement_cut_day  SMALLINT NOT NULL CHECK (statement_cut_day BETWEEN 1 AND 31),  -- statement closes this day; purchases on or after it go to the next statement (§6.1)
    due_day            SMALLINT NOT NULL CHECK (due_day BETWEEN 1 AND 31),            -- payment due day; only used to warn when pay_half would pay late (§6.1)
    is_active          BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by_user_id UUID REFERENCES users(id), deleted_at TIMESTAMPTZ,
    -- name unique per household, ignoring case, among rows not deleted:
    -- CREATE UNIQUE INDEX ... ON <table> (household_id, lower(name)) WHERE deleted_at IS NULL
);

CREATE TABLE categories (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id  UUID NOT NULL REFERENCES households(id),
    name          TEXT NOT NULL,                  -- "Hogar", "Suscripciones", "Comida", "Gasolina", "Compras"
    sort_order    INT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by_user_id UUID REFERENCES users(id), deleted_at TIMESTAMPTZ,
    -- name unique per household, ignoring case, among rows not deleted:
    -- CREATE UNIQUE INDEX ... ON <table> (household_id, lower(name)) WHERE deleted_at IS NULL
);

-- Salary, aguinaldo, other income.
CREATE TABLE incomes (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id  UUID NOT NULL REFERENCES households(id),
    user_id       UUID NOT NULL REFERENCES users(id),      -- who receives it
    name          TEXT NOT NULL,                           -- "Salario", "Aguinaldo 2026"
    amount        NUMERIC(12,2) NOT NULL CHECK (amount > 0),  -- per occurrence (salary: per quincena)
    recurrence    recurrence_kind NOT NULL,
    pay_half      SMALLINT CHECK (pay_half IN (1, 2)),     -- required for 'monthly' and 'one_time'
    start_month   DATE NOT NULL,
    end_month     DATE,                                    -- inclusive; NULL = open-ended. Must equal start_month for 'one_time'
    replaces_id   UUID REFERENCES incomes(id),             -- set when this row supersedes an older amount
    notes         TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by_user_id UUID REFERENCES users(id), deleted_at TIMESTAMPTZ
);

-- Fixed costs and subscriptions ("Fijo", "BBVA Fijo" rows).
CREATE TABLE recurring_expenses (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id       UUID NOT NULL REFERENCES households(id),
    name               TEXT NOT NULL,                      -- "Luz", "Camioneta", "YouTube"
    amount             NUMERIC(12,2) NOT NULL CHECK (amount > 0),   -- per occurrence
    category_id        UUID REFERENCES categories(id),
    payment_method_id  UUID REFERENCES payment_methods(id),  -- NULL = paid from the cash/debit bucket (§5.0)
    responsible_user_id UUID REFERENCES users(id),           -- who it's for / pays it; NULL = shared
    recurrence         recurrence_kind NOT NULL,
    pay_half           SMALLINT CHECK (pay_half IN (1, 2)),  -- for 'monthly'/'one_time'; defaults to payment_method.pay_half
    start_month        DATE NOT NULL,
    end_month          DATE,                                 -- inclusive; NULL = open-ended
    covers_category_id UUID REFERENCES categories(id),       -- set-aside fund: cash/debit expenses in this category are paid from it (§5.0)
    replaces_id        UUID REFERENCES recurring_expenses(id),
    notes              TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by_user_id UUID REFERENCES users(id), deleted_at TIMESTAMPTZ
);

-- Purchases paid in installments ("meses sin intereses"): BBVA / Banamex / Liverpool rows.
CREATE TABLE installment_plans (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id            UUID NOT NULL REFERENCES households(id),
    name                    TEXT NOT NULL,                       -- "Mac", "Lentes", "Switch 2"
    responsible_user_id     UUID REFERENCES users(id),           -- who it's for / pays it; NULL = shared
    payment_method_id       UUID NOT NULL REFERENCES payment_methods(id),
    category_id             UUID REFERENCES categories(id),
    total_amount            NUMERIC(12,2) NOT NULL CHECK (total_amount > 0),
    installment_count       SMALLINT NOT NULL CHECK (installment_count > 0),
    installment_amount      NUMERIC(12,2) NOT NULL CHECK (installment_amount > 0),  -- stored, not derived: banks round
    first_charge_month      DATE NOT NULL,                       -- may be in the past
    payoff_amount_override  NUMERIC(12,2) CHECK (payoff_amount_override > 0),  -- bank's quoted payoff ("Para liquidar"); once paid off, the amount actually paid
    paid_off_month          DATE,                                -- set when liquidated early: that month charges the payoff amount, later months nothing (§6.2)
    notes                   TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by_user_id UUID REFERENCES users(id), deleted_at TIMESTAMPTZ,
    CHECK (paid_off_month IS NULL OR payoff_amount_override IS NOT NULL)
);

-- Day-to-day and one-off spending (the "Contado" detail lists). Main screen of the app.
CREATE TABLE expenses (
    id                 UUID PRIMARY KEY,                         -- generated by the client
    household_id       UUID NOT NULL REFERENCES households(id),
    amount             NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    description        TEXT NOT NULL,                            -- "Sam's", "Gasolina", "Woofland"
    spent_on           DATE NOT NULL,
    category_id        UUID REFERENCES categories(id),
    payment_method_id  UUID REFERENCES payment_methods(id),      -- NULL = cash/debit bucket (§5.0)
    responsible_user_id UUID REFERENCES users(id),               -- who it's for / pays it; NULL = shared
    period_month       DATE NOT NULL,                            -- pay period this expense counts against
    period_half        SMALLINT NOT NULL CHECK (period_half IN (1, 2)),
    notes              TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by_user_id UUID NOT NULL REFERENCES users(id), deleted_at TIMESTAMPTZ
);

CREATE INDEX ix_expenses_period ON expenses (household_id, period_month, period_half) WHERE deleted_at IS NULL;
CREATE INDEX ix_expenses_spent_on ON expenses (household_id, spent_on DESC) WHERE deleted_at IS NULL;
CREATE INDEX ix_expenses_responsible ON expenses (household_id, responsible_user_id, period_month) WHERE deleted_at IS NULL;
```

**Validation rules (enforce in Pydantic and, where possible, CHECK constraints)**
- `end_month >= start_month` when present.
- `recurrence = 'one_time'` ⇒ `end_month = start_month` and `pay_half` is set.
- `recurrence = 'monthly'` ⇒ `pay_half` set, or inherited from the payment method at creation.
- `recurrence = 'every_pay_period'` ⇔ `pay_half IS NULL` (it happens in both halves). For a recurring expense on a card, `pay_half` is copied from the card when the card is chosen (at creation, or when an edit changes the card).
- A recurring expense on a card can't be `every_pay_period` (a card is paid once a month, UI_DESIGN §4.8), and only a cash/debit one can be a fund (`covers_category_id` ⇒ `payment_method_id IS NULL`).
- All of the above, plus first-day-of-month columns and the payoff range below, are also CHECK constraints (migration `87b85c6d503a`).
- An amount change (e.g. "Camioneta" 5500 → 6000) is **not** an UPDATE of `amount`: set `end_month` on the old row, insert a new row with `replaces_id` pointing to it. History stays intact.
- Text length limits (Pydantic `max_length`; the columns stay `TEXT`): names (payment methods, categories, incomes, recurring expenses, installment plans, vehicles, fuel stations, household) 40 characters; `expenses.description` 60; `users.display_name` 30; notes 500; passkey `device_label` 40. Leading/trailing whitespace is trimmed; empty after trimming = missing.
- `installment_amount × installment_count` may differ slightly from `total_amount` (rounding). Allow it.
- **Paying off a plan early ("Liquidar")** sets `paid_off_month` and `payoff_amount_override` (required together, enforced by the CHECK). `paid_off_month` must fall within the plan: `first_charge_month <= paid_off_month <= first_charge_month + (installment_count − 1) months`. Undoing a payoff clears both columns (an amount left behind would count as a quote and freeze `remaining_amount`, §6.4). Any plan can be deleted, finished and paid-off ones included, without undoing the payoff; deleting removes its past charges from the forecast too.

### 5.0 Card expenses vs. cash/debit expenses

Day-to-day spending is tracked in two groups, both stored in `expenses` and entered the same way (amount, description, date, category, responsible person):

- **Card expenses:** `payment_method_id` points to a credit card or store card (BBVA, Banamex, Liverpool, Sears, …).
- **Cash/debit expenses:** `payment_method_id IS NULL`. One single bucket for physical cash, debit card and (rarely) bank transfers; it is not split by account and is not a row in `payment_methods`. UI label: "Efectivo / débito".

Rules:
- Each group has its **own screen** in the app (e.g. a list of cash/debit expenses by day); the exact UI is defined in `docs/UI_DESIGN.md`.
- Both groups **count in the pay-period forecast** (§6.3) and both count toward **category budgets** (§5.1).
- Installment plans always need a card (`installment_plans.payment_method_id` is `NOT NULL`).
- **Set-aside funds:** a recurring expense with `covers_category_id` set is money set aside each period for that category (e.g. "Comida y Despensa" covers Supermercado). A cash/debit expense is **covered** when its category equals the `covers_category_id` of a recurring expense active in the expense's period. Covered expenses are logged normally and count toward budgets (§5.1), but **do not count in the forecast**: the fund's fixed amount already does. Overspending a fund is therefore not reflected in the forecast balance (accepted trade-off). Card expenses are never covered.

### 5.1 Budgets (v1, built last)

```sql
-- Monthly spending limit per category. Replaces the sheet's "Presupuesto" row.
CREATE TABLE category_budgets (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id        UUID NOT NULL REFERENCES households(id),
    category_id         UUID NOT NULL REFERENCES categories(id),
    responsible_user_id UUID REFERENCES users(id),     -- whose budget; NULL = shared
    amount              NUMERIC(12,2) NOT NULL CHECK (amount > 0),   -- per calendar month
    start_month         DATE NOT NULL,
    end_month           DATE,                          -- inclusive; NULL = open-ended
    replaces_id         UUID REFERENCES category_budgets(id),         -- amount changes: same pattern as recurring_expenses
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by_user_id UUID REFERENCES users(id), deleted_at TIMESTAMPTZ
);
```
- **Spent** in a month = Σ `expenses.amount` with that `category_id`, same `responsible_user_id`, and `spent_on` in that calendar month, **card and cash/debit expenses alike** (§5.0). A card purchase counts in the month it was made (`spent_on`), not the month it is paid (`period_month`). Recurring expenses and installments are **not** counted (they're commitments, not discretionary spending).
- Show spent / budget / remaining and % used per category for the current month.

### 5.2 Fuel tracking (v1, built last)

Based on the user's fuel sheets (date, liters, amount paid, odometer; optionally station and the car's estimated range before/after filling).

```sql
CREATE TABLE vehicles (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id  UUID NOT NULL REFERENCES households(id),
    name          TEXT NOT NULL,                 -- "Taos"
    is_active     BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by_user_id UUID REFERENCES users(id), deleted_at TIMESTAMPTZ,
    UNIQUE (household_id, name)
);

CREATE TABLE fuel_logs (
    id               UUID PRIMARY KEY,                       -- generated by the client
    household_id     UUID NOT NULL REFERENCES households(id),
    vehicle_id       UUID NOT NULL REFERENCES vehicles(id),
    filled_on        DATE NOT NULL,
    filled_at_time   TIME,                                   -- optional
    liters           NUMERIC(8,3) NOT NULL CHECK (liters > 0),
    total_cost       NUMERIC(12,2) NOT NULL CHECK (total_cost > 0),
    odometer_km      INTEGER NOT NULL CHECK (odometer_km >= 0),
    is_full_tank     BOOLEAN NOT NULL DEFAULT true,          -- efficiency is only computed between full tanks
    station          TEXT,
    range_before_km  INTEGER,                                -- car's estimated range before filling
    range_after_km   INTEGER,                                -- and after
    expense_id       UUID UNIQUE REFERENCES expenses(id),    -- the matching expense, if one was created
    notes            TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by_user_id UUID NOT NULL REFERENCES users(id), deleted_at TIMESTAMPTZ
);
CREATE INDEX ix_fuel_logs_vehicle ON fuel_logs (vehicle_id, odometer_km) WHERE deleted_at IS NULL;
```
- Saving a fuel log can optionally create the linked expense (category Transporte, chosen payment method and responsible person) **in the same transaction**, so gas isn't entered twice.
- `odometer_km` must be greater than the previous log's for that vehicle.
- Derived per log (vs. the previous log of the same vehicle): km driven, days elapsed, price per liter (`total_cost / liters`), km per liter (full-tank to full-tank: km since the previous full tank ÷ liters added since then), cost per km. Summary per vehicle per month; comparison by station.

### 5.3 Category seed list

Seeded when a household is created (`create_household`; migration `c043882a09dc` seeded the households that already existed). Seed these per household, in Spanish because users see them (`sort_order` in this order):

| sort | `name` (stored, shown in UI) | meaning |
|---|---|---|
| 1 | Vivienda | Housing |
| 2 | Supermercado | Groceries |
| 3 | Restaurantes y comida a domicilio | Restaurants & delivery |
| 4 | Transporte | Transportation |
| 5 | Suscripciones | Subscriptions |
| 6 | Tecnología | Technology |
| 7 | Ropa y accesorios | Clothing & accessories |
| 8 | Salud | Health |
| 9 | Entretenimiento | Entertainment |
| 10 | Mascotas | Pets |
| 11 | Regalos y familia | Gifts & family |
| 12 | Otros | Other |

Users can add, rename and reorder later.

## 6. Derived logic (computed, never stored)

### 6.1 Default pay period for a new expense
The UI pre-fills `(period_month, period_half)`; the user can change it.
- Cash/debit (`payment_method_id IS NULL`): the period containing `spent_on` (day ≤ 15 → half 1, else half 2).
- Card with `pay_half = h` and `statement_cut_day = c`:
  1. **Statement close date.** Let `cut(M) = min(c, last day of month M)`. If `spent_on < cut(month of spent_on)`, the purchase is on the statement closing on that date; otherwise (on or after the cut-off day) it is on the statement closing on `cut(next month)`.
  2. **Payment period:** the first period with half `h` whose payday date is **strictly after** the close date.
  - Example, BBVA G (`c = 5`, `h = 1`, due on the 24th): bought 3 dic → closes 5 dic → paid 15 dic; bought 5 or 6 dic → closes 5 ene → paid 15 ene; bought 29 nov → closes 5 dic → paid 15 dic.
- **Late-payment check (card setup only, not per expense):** for a statement closing on `cut(M)`, its due date is the first date with day `min(due_day, last day of that month)` after the close date. If the payment period's payday from step 2 falls after that due date, the card form warns that this quincena would pay late. It is a warning, not a block.

### 6.2 Is a plan/row active in a period `(m, h)`?
- **Recurring expense / income:** `start_month <= m` and (`end_month IS NULL` or `m <= end_month`), and
  - `every_pay_period` → counts in both halves;
  - `monthly` / `one_time` → counts only when `h = pay_half` (or the payment method's `pay_half` if NULL).
- **Installment plan:** `first_charge_month <= m <= first_charge_month + (installment_count − 1) months`, and (`paid_off_month IS NULL` or `m <= paid_off_month`), and `h = payment_method.pay_half`. **Charge** in an active period: `payoff_amount_override` when `m = paid_off_month` (the payoff replaces that month's installment), otherwise `installment_amount`.

### 6.3 Pay-period forecast (replaces sheet rows 49–50)
For each period in a requested range:
```
income   = Σ incomes active in the period
outflow  = Σ recurring_expenses active + Σ charge of active plans (§6.2) + Σ expenses with that period, excluding covered expenses (§5.0)
balance  = income − outflow
```
Return totals plus breakdowns by payment method, by category and by responsible person (user A / user B / shared). Incomes are attributed by `incomes.user_id`.

**Per-person forecast** (the main view for each user; the sheet today is one person's view):
```
person_income   = Σ incomes where user_id = person
person_outflow  = Σ outflows where responsible_user_id = person
                + shared_split × Σ outflows where responsible_user_id IS NULL
person_balance  = person_income − person_outflow
```
`shared_split` is always 0.5 (a constant, not configurable). **Rounding:** the shared half is rounded to cents per item (`ROUND_HALF_UP`), and per-person totals are sums of those rounded halves, so the forecast's rows add up exactly to its totals. The two halves may differ from the full amount by one cent; accepted. Expenses always count for the person in `responsible_user_id`, regardless of who entered them or which card was used. Implement as a Python service function (or a Postgres function), not a table.

### 6.4 Installment remaining balance (for payoff planning)
```
charges_done     = number of active months from first_charge_month whose payday date < today
remaining_count  = installment_count − charges_done   (min 0)
remaining_amount = payoff_amount_override ?? installment_amount × remaining_count
```
For a paid-off plan (`paid_off_month` set) both are 0. The "Liquidar" form pre-fills its amount with `remaining_amount`, counting the installment of the payoff month as not yet paid (e.g. Mac on Banamex, 18 × 1,388.83 starting Oct 2026, paid off Dec 2026: 16 × 1,388.83 = 22,221.28).
The plan's "end date" shown in the UI = `first_charge_month + (installment_count − 1) months`.

### 6.5 Forecast grid (main screen; mirrors the `Deudas` sheet)

The spreadsheet's layout is the target: **rows = items, columns = pay periods**, spanning several years (installments extend 2+ years ahead).

`GET /forecast/grid?from=YYYY-MM&to=YYYY-MM&user_id=…` returns:
- `periods`: ordered list of `(period_month, period_half)` in range.
- `income` row: amount per period (§6.2).
- `sections`, in this order:
  1. **Cash/debit** (§5.0): recurring expenses without a payment method (the sheet's `Fijo` rows), plus one **"One-off"** row summing cash/debit `expenses` per period, excluding covered expenses (§5.0) (expandable, like the card sections).
  2. One section per payment method, ordered by `pay_half` then name. Rows inside: its recurring expenses, its installment plans (each row shows `n/total` progress per cell, e.g. `3/18`; in the payoff month the cell holds the payoff amount, marked as paid off, and later cells are empty), and one **"One-off"** row per payment method that sums `expenses` for each period (expandable to the individual expenses, like the sheet's "Contado" detail lists).
  - Each section has a subtotal per period (sheet rows 53–55).
- `total_outflow` per period (sheet row 49) and `balance` = income − outflow per period (sheet row 50).
- `has_income`: whether the viewed user has any non-deleted `incomes` row. When false, `income` and `balance` are null and the UI shows outflows only (§9).
- Cells with no charge are omitted/null, not 0.
- Amounts follow the per-person rules of §6.3 (shared rows count at 50%; the response marks such rows as shared).

Default range: current month through the **later** of (a) the month the last active installment ends and (b) current month + 6 months, so the grid never shrinks to a couple of columns when no installment plans are active. The 6-month minimum is a starting value, to adjust after real use. UI design (horizontal scrolling, sticky first column, mobile layout) is defined in the UI design phase (build step 1d) and recorded in `docs/UI_DESIGN.md`.

## 7. Mapping from the `Deudas` sheet

| Sheet element | Goes to |
|---|---|
| `C1` Salario (per quincena) | `incomes` — recurrence `every_pay_period` |
| Aguinaldo (`Aguinado 2026!B1`) | `incomes` — recurrence `one_time` |
| Columns `15` / `30` per month | `(period_month, period_half)` = `(…, 1)` / `(…, 2)` |
| Column A group: `BBVA`, `Banamex`, `Liverpool`, `Palacio`, `Sears`, `BBVA Y` | `payment_methods`, all shared. Fixed `pay_half`: BBVA, Palacio → 1 (15th); BBVA Y, Banamex, Liverpool, Sears → 2 (end of month). Palacio and Sears have no purchases yet. In the app the sheet's `BBVA` is named "BBVA G". Cut-off and due days are entered per card at setup |
| Column A label | Only says which card pays the row. **Not** a category |
| `Fijo` rows (Luz, Camioneta, Mantenimiento Depto, Comida y Despensa, Agua) | `recurring_expenses`, `every_pay_period`, no payment method, `responsible_user_id` = the spreadsheet's owner (not shared). "Comida y Despensa" gets `covers_category_id` = Supermercado (§5.0) |
| Other rows | `responsible_user_id` set per row when seeding; confirm with the user row by row |
| `BBVA Fijo` rows (YouTube, Telmex, HBO MAX, Fox, Claude Code, …) | `recurring_expenses`, `monthly`, payment method BBVA |
| Rows with `=total/months` (Lentes `7150/13`, Mac `24999/18`, NO SOPORTE `8096/24`, …) | `installment_plans` |
| `Contado` row + its detail list (rows 61+: Woofland, Cable, Gasolina, Sam's, …) | `expenses` with that card and period |
| `Presupuesto` row | `category_budgets` (§5.1) |
| Row 49 "Suma de gastos corrientes" / row 50 remaining | Computed by §6.3 |
| `Aguinado 2026` "Para liquidar" column | `installment_plans.payoff_amount_override` |

Example rows:

| Table | name | amount | recurrence / plan | payment method | start |
|---|---|---|---|---|---|
| incomes | Salario | 27849.06 | every_pay_period | — | 2026-12 |
| recurring_expenses | Luz | 150.00 | every_pay_period | — | 2026-12 |
| recurring_expenses | YouTube | 319.00 | monthly, half 1 | BBVA | 2026-12 |
| installment_plans | Mac | total 24999.00 | 18 × 1388.83 | Banamex | first charge per bank statement |
| expenses | Sam's | 689.26 | 2026-12, half 1 | BBVA | — |

## 8. Scope

### 8.1 In v1, built last (after the forecast grid works)
- **Budgets per category** — tables in §5.1.
- **Fuel consumption tracking** — tables in §5.2.

### 8.2 Not in v1 (do not build yet; don't block them either)
- Offline mode (IndexedDB + sync). Already prepared: client-generated `expenses.id`, soft deletes, `updated_at`.
- Aguinaldo / payoff scenario simulator (uses §6.4).
- Settling up between the two people (who owes whom). `responsible_user_id` already provides the data for it.

### 8.3 Never
- Multi-currency. Everything is MXN, permanently. Do not add currency columns.

## 9. Decisions

- Each card is always paid in the same quincena (`payment_methods.pay_half`). Every card has its own statement cut-off and due day (both required): the cut-off decides **which statement** a purchase lands on (a purchase on the cut-off day already goes to the next one), and `pay_half` decides **which quincena** that statement is paid in (§6.1). The due day is only used to warn about late payment at card setup.
- `payment_methods` holds only credit cards and store cards. Cash, debit card and transfers are one "cash/debit" bucket, stored as `payment_method_id IS NULL`, with its own screen; it counts in the forecast and in budgets (§5.0).
- Cards are shared. Every expense records who entered it (`created_by_user_id`) and who it's for / pays it (`responsible_user_id`, `NULL` = both).
- The sheet's "Fijo" expenses belong to one person only, not to both. Recurring expenses carry `responsible_user_id`, so forecasts attribute them correctly; entering day-to-day expenses is unaffected.
- Categories are a new list (§5.3); the sheet's column A labels are card names, not categories.
- Shared expenses (`responsible_user_id IS NULL`) are always split 50/50.
- Fixed set-aside amounts (e.g. "Comida y Despensa" for Supermercado) stay in the forecast; the cash/debit purchases paid from them are logged for budgets only and don't count in the forecast (§5.0, `covers_category_id`).
- The forecast is generic per user (`user_id` parameter, defaults to the current user; either user can view the other's). **No user-specific logic anywhere** — no hardcoded user IDs, emails or names in code. **Income is optional per person.** A user with no `incomes` rows (non-deleted, any date) gets an expenses-only view: Inicio shows their outflows instead of a balance and the forecast has no income or balance rows (UI_DESIGN §4.1, §4.6); nothing in setup requires an income. There is no flag or setting: the presence of income rows decides it, so adding or removing income switches the view with no code change. Same for the Inicio summary endpoint when it's built (`has_income`, like §6.5).
- The main forecast screen is a **multi-year grid like the spreadsheet** (§6.5). UI design is defined in `docs/UI_DESIGN.md` (build step 1d).
- Single currency: MXN.

## 10. Open questions

- None blocking. All UI design (including the forecast grid) is settled in build step 1d and recorded in `docs/UI_DESIGN.md`.
