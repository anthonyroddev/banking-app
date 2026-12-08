# Banking App: Personal Finance Tracker

A full-stack app for tracking credit card debt, utilization, and spending, and for deciding how to split a bank balance between paying down debt, saving, and spending.

It has a React + TypeScript dashboard backed by a FastAPI + SQLite API. A Python command-line app uses the same database and data layer.

![Financial State view: bank balance, total card debt, and a recommended split](docs/screenshots/financial-state.png)

| Debt by card | Spending over time | Transaction ledger |
|---|---|---|
| ![Debt distribution donut chart](docs/screenshots/debt-chart.png) | ![Daily spending line chart](docs/screenshots/spending-over-time.png) | ![Transaction table with running debt and utilization](docs/screenshots/transactions.png) |

*Screenshots show simulated demo data from `seedDemo.py`. No real accounts are involved.*

## Features

- **Purchases and payments per card.** Debt and utilization update with every entry.
- **Edit or delete any past transaction.** Every later balance for that card is recalculated, so the running totals stay correct.
- **Financial State.** Recommends how to split your bank balance based on whether you carry card debt:
  - **Debt state:** 70% toward debt (never more than you owe), 15% savings, 15% spending
  - **Savings state** (balance under $100), **Target state** (saving for a goal), and **Normal state**, each with its own split
- **Charts.** Total spending per card, spending between two dates, debt distribution, and utilization per card.
- **Credit limit changes.** Utilization is recalculated against the new limit.
- **Subscriptions.** Monthly subscription cost and what's left of your balance afterward.
- **Two interfaces.** The web dashboard and the Python CLI (with matplotlib charts) share one data layer.

## Tech stack

| Layer | Tools |
|---|---|
| Frontend | React 19, TypeScript, Vite, Recharts |
| API | Python, FastAPI, Pydantic |
| Data | SQLite (`sqlite3`) |
| CLI | Python, matplotlib |
| Tests / CI | pytest, FastAPI `TestClient`, GitHub Actions |

## How it works

```mermaid
flowchart LR
    Web["React dashboard<br/>frontend/"] -->|"fetch (JSON)"| API["FastAPI<br/>backend/fast.py"]
    CLI["Python CLI<br/>backend/databases/ingest.py"] --> DB
    API --> DB["ingestDB.py<br/>data layer"]
    DB --> SQL[("SQLite<br/>ingestDB.db")]
```

**The ledger.** Every purchase, payment, or new card is one row in the `ingest` table. Each row stores what happened (`amount` spent or `payment` made) and a snapshot of the card right after it: running `total`, credit limit, and utilization. A card's current state is its newest row.

**Keeping history consistent.** If you edit or delete an old row, every snapshot after it would be wrong. `recalculateCard()` fixes this by replaying that card's rows in order: `total = Σ amount − Σ payment`. Utilization is recomputed against each row's limit.

**Schema migration.** Payments used to be stored only as a drop in `total`. `addPaymentColumn()` upgrades older databases: it adds the `payment` column and backfills it from the difference between consecutive totals, so old data keeps working.

**Validation.** The data layer raises `ValueError` for unknown cards or rows. The API turns those into `400` responses with a readable message, and Pydantic rejects malformed request bodies with `422`.

## Getting started

Requires **Python 3.10+** and **Node.js 20.19+**. Clone the repo, then from its root:

```bash
pip install -r requirements.txt
```

**1. (Optional) Load demo data.** It only runs on an empty database, so it never mixes into real data.

```bash
cd bankingApp/backend/databases
python seedDemo.py
```

**2. Start the API** (interactive docs at http://localhost:8000/docs):

```bash
cd bankingApp/backend
uvicorn fast:app --reload
```

**3. Start the web dashboard**, then open http://localhost:5173:

```bash
cd bankingApp/frontend
npm install
npm run dev
```

**Or use the CLI:**

```bash
cd bankingApp/backend/databases
python ingest.py
```

### Demo data

`seedDemo.py` simulates about four months of everyday use across four cards, ending today:

- weekly groceries, gas every ~10 days, and eating out a couple of times a week
- monthly subscriptions and occasional entertainment and shopping
- a trip (flight, hotel, meals) that shows up as a spending spike
- different payment habits: 90% of the balance on one card, a fixed $400 on another, one paid in full every month
- a store card that gets paid off, and a credit limit increase partway through

It uses a fixed random seed, so the demo comes out the same every time.

### Configuration

| Variable | Default | Purpose |
|---|---|---|
| `INGEST_DB_PATH` | `bankingApp/backend/databases/ingestDB.db` | Point the API, CLI, or seed script at a different database, e.g. a separate demo file |
| `VITE_API_BASE` | `http://localhost:8000` | Where the web dashboard sends API requests |

The database is created automatically on first run and is git-ignored, so personal data never gets committed.

## Tests

```bash
pytest
```

There are 46 tests covering:
- the ledger math: spending, payments (including back-to-back payments), editing and deleting past rows, limit changes, and the schema migration
- every API endpoint, including error responses and CORS
- the financial-state rules
- the demo data: it stays consistent with a full recalculation and never mixes into an existing database

Each test runs against its own temporary database. GitHub Actions runs the tests and the frontend type-check/build on every push.

## API

| Method | Route | What it does |
|---|---|---|
| `GET` | `/rows` | Every transaction, newest first |
| `GET` | `/cards` | Current debt, limit, and utilization per card |
| `GET` | `/spending/per-card` | Total spent on each card |
| `GET` | `/spending/range?start=&end=` | Spending per day, with zero-spend days filled in |
| `POST` | `/cards` | Add a card with its current debt and limit |
| `POST` | `/spending` | Log a purchase |
| `POST` | `/payments` | Log a payment |
| `PATCH` | `/rows/{id}` | Change a row's amount, date, or description (totals recalculated) |
| `PATCH` | `/cards/{name}/limit` | Change a card's credit limit |
| `DELETE` | `/rows/{id}` | Delete one row (totals recalculated) |
| `DELETE` | `/rows` | Delete every row |

## Project structure

```
bankingApp/
├── backend/
│   ├── fast.py                 # FastAPI app
│   ├── subscriptions.py
│   ├── databases/
│   │   ├── ingestDB.py         # data layer: every SQLite query lives here
│   │   ├── ingest.py           # CLI menu
│   │   └── seedDemo.py         # simulated demo data for an empty database
│   └── functions_folder/
│       ├── stateFunctions.py   # financial-state rules
│       └── graphPlots.py       # matplotlib charts for the CLI
├── frontend/                   # React + TypeScript dashboard
│   └── src/
│       ├── api.ts              # typed client for every API route
│       └── main.tsx            # views, charts, and app shell
└── tests/                      # pytest suite
```

## Limitations and next steps

- The bank balance is typed in by hand and stored in the browser. Recording a card payment doesn't deduct it from the balance yet.
- Single user and local only: no accounts or authentication.
- No connection to real banks; everything is entered manually.
