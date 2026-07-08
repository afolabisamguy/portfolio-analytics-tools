# Portfolio Analytics Tool

Ingests daily stock price data from CSV, computes portfolio-level performance
metrics (returns, volatility, Sharpe ratio, drawdown), stores everything in
PostgreSQL, and generates interactive visualizations plus fund-style monthly
reports via SQL.

## Folder structure

```
portfolio-analytics-tool/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── main.py                  # CLI entry point
├── data/
│   └── sample_prices.csv    # sample dataset (4 tickers, ~6 months, business days)
├── sql/
│   ├── schema.sql            # table definitions
│   ├── monthly_report.sql    # fund-style monthly performance report
│   └── drawdown_analysis.sql # distinct drawdown episode detection
├── src/
│   ├── db.py                 # DB connection + schema init
│   ├── ingest.py              # CSV validation and load
│   ├── metrics.py             # returns / volatility / Sharpe / drawdown
│   └── visualize.py           # Plotly interactive charts
└── output/                   # generated HTML charts land here (gitignored)
```

## Setup

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edit .env with your PostgreSQL credentials
```

Requires a running PostgreSQL instance you have credentials for.

## Input CSV format

```
date,ticker,close,shares
2025-01-02,AAPL,181.66,50
2025-01-02,MSFT,342.10,30
```

- `close`: closing price for the ticker that day
- `shares`: number of shares held that day (position size, not dollar amount)

Portfolio value each day = sum of `close * shares` across all tickers.

## Usage

```bash
# 1. Create tables (run once)
python main.py init

# 2. Load a day's (or a full history's) prices
python main.py ingest data/sample_prices.csv

# 3. Compute returns, volatility, Sharpe, drawdown and store in Postgres
python main.py compute data/sample_prices.csv

# 4. Build interactive HTML dashboards
python main.py visualize data/sample_prices.csv

# Or run everything in one shot:
python main.py all data/sample_prices.csv
```

Charts are written to `output/`:
- `performance.html` — portfolio value + cumulative return over time
- `allocation.html` — asset allocation as of the latest date
- `drawdown.html` — underwater equity chart

## Metrics

- **Daily return**: `pct_change()` of total portfolio value
- **Cumulative return**: compounded daily returns from day 1
- **Volatility (30d rolling, annualized)**: `std(daily_return, window=30) * sqrt(252)`
- **Sharpe ratio (30d rolling, annualized)**: `(mean(daily_return, window=30) * 252 - risk_free_rate) / volatility_30d`
- **Drawdown**: `portfolio_value / running_peak - 1`

`RISK_FREE_RATE` and `ROLLING_WINDOW_DAYS` are configurable in `.env`.

## Monthly reporting (SQL)

`sql/monthly_report.sql` produces a fund-style report per calendar month:
beginning NAV, ending NAV, monthly return %, YTD return %, annualized
volatility, average Sharpe ratio, and max drawdown. Run it directly with
`psql` or any BI tool pointed at the `portfolio_metrics` table:

```bash
psql -d portfolio_db -f sql/monthly_report.sql
```

`sql/drawdown_analysis.sql` isolates distinct drawdown episodes (peak, trough,
recovery date, depth, duration) rather than the raw daily series, which is
usually what you want for a risk report.

## Notes / next steps

- The ingestion upsert is idempotent on `(date, ticker)`, so re-running with
  corrected data or a new day's CSV is safe.
- `main.py all` is meant for local/dev iteration. For production, wire
  `ingest` into a daily cron/Airflow job and `compute` + `visualize` into a
  separate scheduled step.
- No benchmark comparison (e.g. vs S&P 500) is included yet — a natural next
  addition given `SPY` is already in the sample data as a candidate benchmark.
