# Finanzas YG

A private expense tracker and pay-period forecast for a two-person household, built to replace the spreadsheet we used to plan our money. It's an installable PWA for the iPhone home screen, plus a web app for the desktop. The UI is in Spanish (Mexico).

> **Status:** in active development. Sign-in, cards and categories are done; see the [roadmap](#roadmap).

## Why

For years we planned every *quincena* (pay period, paid on the 15th and on the last day of the month) in a spreadsheet: salaries, fixed costs, credit-card statements, purchases in monthly installments, and day-to-day spending. The spreadsheet worked, but it was slow to update from a phone, easy to break, and it couldn't answer the question we actually cared about: **how much will each of us have left each quincena, months ahead?**

Finanzas YG keeps the spreadsheet's model and adds what it was missing:

- **Quick entry from the phone.** Logging an expense takes a few taps, right after paying.
- **A forecast that does the math.** Every income, fixed expense, card statement and installment lands in the right quincena on its own, for at least six months ahead, laid out as a multi-year grid like the spreadsheet.
- **Two people, one household.** Both see everything. Each expense records who entered it and who it's for: one person, the other, or both (split 50/50). Each person gets their own forecast, and income is optional per person.

## How it models money

- **Pay periods.** Everything is planned per quincena: half 1 is paid on the 15th, half 2 on the last day of the month.
- **Cards, the way banks bill them.** Each card has a statement cut-off day, a due day and the quincena it's paid in. A purchase lands on the statement its date belongs to, and that statement is paid in the card's quincena. The app warns when that schedule would mean paying late.
- **Cash/debit.** Cash, debit cards and transfers share one bucket, apart from the cards.
- **Fixed expenses and incomes** repeat every quincena, monthly or once. An amount change keeps the old amount in its history instead of overwriting it.
- **Set-aside funds.** A fixed amount reserved for a category, such as groceries. The cash purchases it pays for are still logged and count toward budgets, but they aren't counted twice in the forecast.
- **Meses sin intereses.** Interest-free purchases in monthly installments. The app shows how many installments are paid and what's left to pay off, and handles paying a plan off early.
- **Money is exact.** Amounts are stored as `NUMERIC(12,2)` and handled as `Decimal`, never as floats. The only currency is MXN.

## Built with

| Layer | Stack |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS v4, TanStack Router and Query, React Hook Form + Zod, Radix primitives |
| Backend | Python 3.14, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), Alembic |
| Database | PostgreSQL (Neon in production, Podman locally) |
| Auth | Passkeys (WebAuthn, Face ID), no passwords; invite-only sign-up, recovery codes |
| Hosting | Vercel (static frontend and Python functions) |
| Tooling | pnpm, uv, ruff, pytest, Vitest, ESLint, Prettier, openapi-typescript |

Design decisions are written down before the code: [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) (schema and money rules), [`docs/API.md`](docs/API.md) (REST conventions) and [`docs/UI_DESIGN.md`](docs/UI_DESIGN.md) (screens, interactions and visual design).

## Roadmap

Each build step is a GitHub issue, with its pieces as sub-issues. See the [open issues](../../issues).

1. Repository and tooling setup, UI design
2. Sign-in with passkeys: invites, sessions, recovery codes
3. Cards and categories
4. Incomes, fixed expenses and installment plans
5. Expenses: the main entry screen
6. Forecast grid
7. Budgets per category
8. Fuel tracking

## About this project

This is a personal project, built for two real users and not meant for anyone else to sign up. It's also how I'm learning Python and FastAPI, coming from ASP.NET and C#, and it was built together with [Claude Code](https://claude.com/claude-code).
