-- schema.sql
-- Core tables for the portfolio analytics tool.
-- Run once against your PostgreSQL database before the pipeline's first use.

CREATE TABLE IF NOT EXISTS raw_prices (
    id          SERIAL PRIMARY KEY,
    date        DATE NOT NULL,
    ticker      TEXT NOT NULL,
    close       NUMERIC(14,4) NOT NULL,
    shares      NUMERIC(14,4) NOT NULL,
    loaded_at   TIMESTAMP NOT NULL DEFAULT now(),
    UNIQUE (date, ticker)
);

CREATE TABLE IF NOT EXISTS asset_daily_value (
    date            DATE NOT NULL,
    ticker          TEXT NOT NULL,
    market_value    NUMERIC(16,4) NOT NULL,
    weight          NUMERIC(8,6) NOT NULL,
    PRIMARY KEY (date, ticker)
);

CREATE TABLE IF NOT EXISTS portfolio_metrics (
    date                DATE PRIMARY KEY,
    portfolio_value     NUMERIC(16,4) NOT NULL,
    daily_return        NUMERIC(10,6),
    cumulative_return   NUMERIC(10,6),
    volatility_30d      NUMERIC(10,6),
    sharpe_30d          NUMERIC(10,6),
    drawdown            NUMERIC(10,6)
);

CREATE INDEX IF NOT EXISTS idx_raw_prices_date ON raw_prices (date);
CREATE INDEX IF NOT EXISTS idx_asset_daily_value_date ON asset_daily_value (date);
CREATE INDEX IF NOT EXISTS idx_portfolio_metrics_date ON portfolio_metrics (date);
