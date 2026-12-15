# Orbit — PayAssured Technology Hub

A lightweight internal workspace for tracking company-owned IT equipment, employee assignments, software licenses, subscription renewals, and recurring technology spend. All dashboard totals and expense allocations are calculated from relational database records by the API; the browser does not contain sample dashboard values.

## What’s included

- Employee directory with department/search filters, unique employee IDs and emails, and inline profile updates.
- IT inventory with asset creation and editing, category/status/employee filters, search, purchase-date and price sorting, active-employee assignment, unassignment, and status controls.
- Subscription register with search and status/category/billing-cycle filters, renewal actions, license tracking, auto-renewal information, and unused-license allocation.
- Dashboard with the 12 requested inventory and spend metrics, charts for spend by category and provider, upcoming renewals, and warranty expiries.
- FastAPI validation, clear HTTP errors, CORS, PostgreSQL constraints/indexes, generated OpenAPI docs, a fictional-data seed script, and focused API tests.
- Responsive React interface, loading and empty states, filters, confirmation prompts, and success/error feedback.

## Technology

- **Frontend:** React 18, React Router, Vite, custom responsive CSS.
- **Backend:** Python 3.11+, FastAPI, Pydantic 2, SQLAlchemy 2.
- **Database:** PostgreSQL 16+ (psycopg 3 driver).
- **Tests:** pytest, FastAPI TestClient; tests use an isolated in-memory SQLite database and do not need PostgreSQL.

## Project layout

```text
backend/
  app/main.py          API, models, validation, calculations
  seed.py              Repeat-safe illustrative sample-data loader
  requirements.txt
  tests/               Focused API and calendar-calculation tests
db/schema.sql          PostgreSQL schema and indexes
frontend/
  src/App.jsx          Pages, navigation, forms, dashboard
  src/api.js           REST API client
  src/styles.css       Responsive application styles
  package.json
screenshots/           UI captures
.env.example           Environment variable template
docker-compose.yml     Optional PostgreSQL service
```

## Prerequisites

- Python 3.11 or newer.
- Node.js 20 or newer and npm.
- PostgreSQL 16 or newer. Alternatively, install Docker Desktop and use the provided Compose service.

## Setup

Run commands from the project root (`pay`).

### 1. Configure the database

Copy the example environment file and set a private password. In PowerShell:

```powershell
Copy-Item .env.example .env
```

The template's credentials are for local development only; change `POSTGRES_PASSWORD` and the matching password in `DATABASE_URL` before using a shared or production database. Do not commit `.env`.

**With Docker Desktop:**

```powershell
docker compose up -d db
```

The API creates the tables on its first startup. `db/schema.sql` is also provided for environments where schema changes are managed explicitly.

**With an existing local PostgreSQL installation:**

Create a database role and database (using your own local password), then set `DATABASE_URL` in `.env` to a PostgreSQL SQLAlchemy URL:

```text
CREATE USER payassured WITH PASSWORD 'your-local-password';
CREATE DATABASE payassured OWNER payassured;
```

Set this URL in `.env`:

```text
DATABASE_URL=postgresql+psycopg://payassured:your-local-password@localhost:5432/payassured
```

### 2. Install and start the backend

```powershell
cd backend
py -3 -m venv ..\.venv
..\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

FastAPI docs are available at [http://localhost:8000/docs](http://localhost:8000/docs). The health check at `/health` confirms that the database connection works. The API reads the project-root `.env` automatically.

### 3. Add sample data

In another PowerShell terminal:

```powershell
cd backend
..\.venv\Scripts\Activate.ps1
python seed.py
```

The seed inserts five fictional employees, ten assets, and eight subscriptions. It anchors upcoming renewal and warranty dates to the current date in `Asia/Kolkata`, and does nothing if employee records already exist.

### 4. Install and start the frontend

In another PowerShell terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). By default, the browser client calls `http://localhost:8000`. To change this, set `VITE_API_URL` in `frontend/.env` (see `frontend/.env.example`) before starting the dev server. The API's allowed browser origins are controlled by the comma-separated `CORS_ORIGINS` variable.

### 5. Run checks

Backend tests (no running PostgreSQL server required):

```powershell
cd backend
..\.venv\Scripts\Activate.ps1
pytest
```

Frontend production build:

```powershell
cd frontend
npm run build
```

## API reference

Successful responses wrap results in `data`. Errors use FastAPI's `detail` field; invalid input returns `422`, unknown records return `404`, and uniqueness or state conflicts return `409`.

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` / `GET` | `/employees` | Create/list; list accepts `department`, `status`, and `search`. |
| `GET` / `PATCH` | `/employees/{id}` | Read/update a teammate. |
| `POST` / `GET` | `/assets` | Create/list; list accepts `category`, `status`, `assigned_employee_id`, `search`, `sort_by`, and `sort_order`. |
| `GET` / `PATCH` | `/assets/{id}` | Read/update asset details and status. |
| `POST` | `/assets/{id}/assign` | Assign an available asset to an active employee (`{"employee_id": 1}`). |
| `POST` | `/assets/{id}/unassign` | Unassign an asset and return it to Available. |
| `POST` / `GET` | `/subscriptions` | Create/list; list accepts `status`, `category`, `billing_cycle`, and `search`. |
| `GET` / `PATCH` | `/subscriptions/{id}` | Read/update subscription details. |
| `POST` | `/subscriptions/{id}/renew` | Advance an active subscription by one calendar billing period. |
| `GET` | `/dashboard/summary` | Database-backed dashboard KPIs. |
| `GET` | `/dashboard/expenses` | Monthly-equivalent spend by category/provider and active license metrics. |
| `GET` | `/dashboard/upcoming-renewals` | Active renewals and non-retired assets expiring in the next 30 days. |
| `GET` | `/health` | Database connectivity check. |

Interactive request/response documentation is generated at `/docs`.

## Business rules

- All costs use PostgreSQL `NUMERIC(12,2)` and are displayed in INR.
- Monthly equivalents divide the cycle cost by 1, 3, 6, or 12; annual equivalents multiply monthly equivalents by 12. Expired and cancelled subscriptions do not contribute to expense totals or active unused-license estimates.
- Estimated unused-license cost is monthly equivalent cost × unused licenses ÷ purchased licenses. It is an allocation estimate, not guaranteed savings. Plans below 50% utilization are highlighted.
- Renewal moves the existing renewal date forward by one calendar month, quarter, half-year, or year. End-of-month dates are clamped to the target month's last day.
- New assets start Available. Assignment requires an available asset and active employee; assigned assets cannot be assigned twice or moved to another status without first being unassigned.
- The server uses the `Asia/Kolkata` timezone for dashboard date windows and seeded relative dates. It includes renewal/warranty dates from today through 30 days ahead.

## Screenshots

The `screenshots/` directory contains the dashboard, asset inventory and detail, and subscription inventory and detail views.
![image alt](https://github.com/soniyaukey/Orbit-PayAssured-Technology-Hub/blob/73a34ebcde092bd61496a6660add9c221b2ccf7c/Screenshot%202026-12-15%20091520.png)
![image alt](https://github.com/soniyaukey/Orbit-PayAssured-Technology-Hub/blob/6fa41888b4805e950ca4fa38d1660a8e2234d788/Screenshot%202026-12-15%20091715.png)
![image alt](https://github.com/soniyaukey/Orbit-PayAssured-Technology-Hub/blob/6fa41888b4805e950ca4fa38d1660a8e2234d788/Screenshot%202026-12-15%20091728.png)
![image alt](https://github.com/soniyaukey/Orbit-PayAssured-Technology-Hub/blob/6fa41888b4805e950ca4fa38d1660a8e2234d788/Screenshot%202026-12-15%20091741.png)

## Limitations

- Authentication, authorization, payment processing, and background reminder delivery are not implemented; this is an internal-assignment demo.
- SQLAlchemy creates tables at application startup for easy local setup. For production, use reviewed/versioned migrations, a managed secret store, and a production-grade ASGI deployment.
- Asset assignment changes are represented by the current employee/status only; an assignment audit-history table is not included.

## Deployed link
The project (Orbit — PayAssured Technology Hub) is deployed and running:

App URL: https://5173-ifdgrfvl30wzyqjuzoykk-7741bd04e45bfc55.preview.raccoonai.tech
API / Swagger Docs: https://8000-ifdgrfvl30wzyqjuzoykk-7741bd04e45bfc55.preview.raccoonai.tech/docs
