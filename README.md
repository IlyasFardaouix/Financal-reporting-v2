# Financial Reporting v2

> ETL pipeline + macroeconomic adjustment layer + web dashboard for financial Excel workbooks — built for Morocco context (HCP, BAM, FRED).

![Python](https://img.shields.io/badge/python-3.12-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-embedded-003B57?logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

---

## What is this?

Started as a quick script to stop copy-pasting Excel numbers into PowerPoint. Turned into a proper pipeline after the third time someone sent me a "final_FINAL_v3.xlsx".

**Financial Reporting v2** ingests any financial Excel workbook (sales, budget, balance sheet, HR, aging…), cleans it up, loads it into SQLite, and — this is the part I'm actually proud of — **deflates every monetary series** using real Morocco macroeconomic data (HCP CPI, BAM policy rate, World Bank, FRED). The frontend lets you flip between nominal and inflation-adjusted views in one click.

### What it does end-to-end

```
Excel workbooks  →  ETL  →  SQLite (pfa.db)
                                ↓
         Macro data (HCP / FRED / World Bank / BAM)
                                ↓
              *_real parallel tables (CPI/PPI deflated + PV)
                                ↓
              EcoEye2 web UI  (FastAPI + React)
```

---

## Features

### ETL Pipeline
- Reads **any Excel workbook** — just point it at a file and describe the sheets in `config/settings.py`
- Seven transform types covering every common financial layout:

| Type | What it handles |
|------|----------------|
| `transactional` | Row-per-transaction: partner, month, amount |
| `budget` | Budget/forecast tables with a label column |
| `balance_sheet` | Wide sheet with monthly date columns → melted long format |
| `mapping` | Account code → chart-of-accounts hierarchy |
| `aging` | Client/supplier aging buckets |
| `time_series` | Any wide time-series → melted long |
| `generic` | Just clean names, drop empties, deduplicate |

- Schema validation on every load (pandera) — bad rows are caught early, not silently swallowed
- Parquet snapshots alongside SQLite for quick re-analysis in notebooks

### Economic Adjustment Layer
Fetches macro indicators from four sources, in priority order:

| # | Source | What you get |
|---|--------|-------------|
| 1 | **HCP** (hcp.ma) | Latest IPC / IPPI — scrapes the article page, grabs the linked Excel if there is one |
| 2 | **FRED** | `MARCPIALLMINMEI` monthly Morocco CPI (needs `FRED_API_KEY`) |
| 3 | **World Bank** | `FP.CPI.TOTL`, GDP deflator fallback for IPPI when HCP is down |
| 4 | **BAM** | Policy rate from a hand-maintained CSV, expanded to monthly |

Each monetary column gets three new columns in the `*_real` table:
- `cpi_deflator` / `ppi_deflator` — index relative to your `BASE_PERIOD`
- `amount_real_<base>` — deflated to constant prices
- `amount_pv_<refdate>` — present value discounted to your reference date

### EcoEye2 (web UI)
Full-stack interface for everything above:

- **Ingest** — drag-and-drop Excel upload + one-click ETL run
- **Data** — browse any SQLite table, paginate, edit cells inline (admin only)
- **Adjustments** — trigger macro fetch and apply the real-value layer
- **Visualize** — overlay nominal vs. real time series on the same chart
- **Insights** — KPI cards (total revenue, margin, top partners) with period comparison
- **Settings** — current DB path, user info, environment

Built with FastAPI + React 19 + Tailwind + Recharts + TanStack Table.

JWT auth with three roles: `admin`, `analyst`, `viewer`.

---

## Quick start

### Option 1 — Full stack (dev mode, two terminals)

```bash
# Python dependencies
pip install -r requirements.txt

# Terminal 1 — API (http://localhost:8000)
python run_ecoeye2.py

# Terminal 2 — SPA (http://localhost:5173)
cd ecoeye2/web
npm install
npm run dev
```

Open http://localhost:5173. Default credentials: `admin` / `admin123` (change these before putting it anywhere public).

### Option 2 — Single server (production build)

```bash
cd ecoeye2/web && npm run build
uvicorn ecoeye2.server.main:app --host 0.0.0.0 --port 8000
# Everything at http://localhost:8000
```

### Option 3 — Docker

```bash
docker compose build
docker compose up
```

Mount your data:
```yaml
# docker-compose.yml override
volumes:
  - ./data/raw:/app/data/raw
  - ./db:/app/db
```

---

## ETL usage (CLI)

```bash
# Run all configured sources
python run_etl.py

# Run a single table by name
python run_etl.py data_reel

# Inspect what's in the DB afterwards
python verify_db.py
```

---

## Economic adjustments (CLI)

```bash
# 1. Pull fresh macro data into econ_indicators
python run_econ.py fetch

# Only refresh one provider
python run_econ.py fetch --source worldbank

# 2. Build the *_real parallel tables
python run_econ.py apply

# Both in one shot
python run_econ.py all
```

---

## Adding a new Excel source

1. Drop the file in `data/raw/`
2. Open `config/settings.py` and add an entry:

```python
SOURCES = {
    "my_report.xlsx": {
        "revenue": {
            "sheet_name": "Sheet1",
            "header_row": 0,
            "usecols": "A:F",
            "transform_type": "transactional",
        },
        "balance": {
            "sheet_name": "Bilan",
            "header_row": 9,
            "usecols": None,        # None = all columns
            "transform_type": "balance_sheet",
        },
    },
}
```

3. `python run_etl.py`

That's it. The table is now queryable in the web UI.

---

## Configuration

### `config/settings.py`
- `SOURCES` — maps each Excel file to its sheets and transform config
- `DB_PATH` — SQLite file location (also overridable via `ECOEYE2_DB_PATH` env var)
- `DATA_RAW_DIR` — where to look for Excel files (also `ECOEYE2_RAW_DIR`)

### `config/econ_settings.py`
- `BASE_PERIOD` — anchor month for deflation, e.g. `"2023-01"`
- `INDICATOR_CHAIN` — per-indicator source priority (CPI, PPI, policy rate)
- `ADJUSTMENTS` — which tables get deflated, which column is the amount, which index to use
- `DISCOUNT` — annual rate + PV reference date

### Environment variables (copy `.env.example` → `.env`)

| Variable | Default | Description |
|----------|---------|-------------|
| `FRED_API_KEY` | — | Monthly Morocco CPI via FRED. Get one free at fred.stlouisfed.org |
| `ECOEYE2_JWT_SECRET` | `changeme-in-production` | **Must change in production** |
| `ECOEYE2_JWT_EXPIRE_MINUTES` | `480` | Token lifetime (8 h) |
| `ECOEYE2_ADMIN_PASSWORD` | `admin123` | Admin user password |
| `ECOEYE2_ANALYST_PASSWORD` | `analyst123` | Analyst user password |
| `ECOEYE2_VIEWER_PASSWORD` | `viewer123` | Read-only user password |
| `ECOEYE2_DB_PATH` | `db/pfa.db` | Path to SQLite database |
| `ECOEYE2_RAW_DIR` | `data/raw` | Directory scanned for Excel uploads |
| `ECOEYE2_CORS_ORIGINS` | `localhost:5173,localhost:3000` | Allowed CORS origins (comma-separated) |

---

## Project structure

```
financial-reporting-v2/
├── config/
│   ├── settings.py          # Source mappings, paths, logging
│   ├── econ_settings.py     # Macro config: BASE_PERIOD, ADJUSTMENTS, DISCOUNT
│   └── bam_policy_rates.csv # BAM key rate history (hand-maintained)
├── data/
│   ├── raw/                 # Drop Excel files here (.gitignored)
│   ├── processed/           # Parquet snapshots
│   └── econ/cache/          # Cached macro fetches (.gitignored)
├── db/
│   └── pfa.db               # SQLite database (.gitignored)
├── etl/
│   ├── extract.py           # openpyxl → DataFrames
│   ├── transform.py         # Type dispatch: transactional, budget, balance_sheet…
│   ├── load.py              # Write to SQLite + optional Parquet
│   ├── pipeline.py          # Orchestrates extract→transform→load per source
│   └── schemas.py           # Pandera schema definitions
├── econ/
│   ├── fetcher.py           # Top-level fetch dispatcher
│   ├── apply.py             # Build *_real tables
│   ├── sources/             # Per-provider clients (HCP, FRED, World Bank, BAM)
│   └── adjusters/           # CPI/PPI deflator + PV helpers
├── auth/
│   ├── jwt_handler.py       # Token create / verify / decode
│   ├── users.py             # In-memory user store with bcrypt passwords
│   ├── models.py            # Pydantic models: User, Token, TokenData
│   └── dependencies.py      # FastAPI dependency injection: get_current_user
├── ecoeye2/
│   ├── server/
│   │   ├── main.py          # FastAPI app, CORS, logging middleware
│   │   ├── routes/          # auth, uploads, pipeline, tables, analytics, reporting, econ
│   │   ├── dbutil.py        # SQLite helpers
│   │   ├── deps.py          # Route-level dependencies
│   │   └── security.py      # Role guard decorators
│   └── web/                 # React + Vite SPA
│       └── src/
│           ├── pages/       # IngestPage, DataPage, AdjustmentsPage, VisualizePage…
│           └── components/  # Layout, shared UI
├── tests/                   # pytest suite
├── run_etl.py
├── run_econ.py
├── run_ecoeye2.py
├── create_sample_data.py    # Generate a minimal fake workbook for testing
├── verify_db.py             # Quick DB inspection helper
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## API reference

The FastAPI app auto-generates interactive docs at **http://localhost:8000/docs**.

Key endpoints:

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/v1/auth/login` | — | Get JWT token |
| `GET` | `/api/v1/health` | — | Liveness check |
| `POST` | `/api/v1/uploads/` | admin | Upload an Excel file |
| `POST` | `/api/v1/pipeline/etl` | admin | Run ETL (all or one table) |
| `POST` | `/api/v1/pipeline/econ` | admin | Fetch macro + apply real layer |
| `GET` | `/api/v1/tables/` | viewer+ | List all tables in the DB |
| `GET` | `/api/v1/tables/{table}` | viewer+ | Paginated rows |
| `PATCH` | `/api/v1/tables/{table}/{row_id}` | admin | Edit a row |
| `GET` | `/api/v1/analytics/series` | viewer+ | Nominal + real time series |
| `GET` | `/api/v1/reporting/kpis` | viewer+ | Period KPIs |
| `GET` | `/api/v1/reporting/top-partners` | viewer+ | Partner rankings |
| `GET` | `/api/v1/econ/indicators` | viewer+ | Macro indicator history |

---

## Running tests

```bash
pytest tests/ -v
pytest tests/ --cov=etl --cov=econ --cov=auth --cov-report=term-missing
```

---

## Tech stack

| Layer | Tech |
|-------|------|
| Language | Python 3.12 |
| Data | pandas, openpyxl, pyarrow |
| Validation | pandera |
| Web scraping | requests, BeautifulSoup4, lxml |
| API | FastAPI, uvicorn, httpx |
| Auth | python-jose (JWT), passlib (bcrypt) |
| Database | SQLite (embedded) + Parquet cache |
| Frontend | React 19, Vite 8, TypeScript |
| UI | Tailwind CSS v4, Recharts, TanStack Table |
| Deployment | Docker + Docker Compose |

---

## Known limitations / rough edges

- HCP scraping is brittle — the article pages change layout every few months. If the fetch falls back to World Bank for CPI, that's why.
- The user store is in-memory (seeded from env vars). If you need a real user database, you'll need to swap out `auth/users.py`.
- Wide sheets with >200 date columns will melt slowly on first run — worth profiling if you hit that.
- `FRED_API_KEY` is optional but the monthly Morocco CPI chain is noticeably more accurate than the annual World Bank series, so worth getting one.

---

## License

MIT
