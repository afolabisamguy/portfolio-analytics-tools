"""
metrics.py
Computes portfolio-level metrics from raw price/shares data:
    - daily portfolio value and per-asset market value/weight
    - daily and cumulative returns
    - rolling annualized volatility
    - rolling Sharpe ratio
    - drawdown series

All functions operate on plain pandas DataFrames so they can be tested
without a live database connection.
"""

import os
import numpy as np
import pandas as pd
from sqlalchemy import text

TRADING_DAYS_PER_YEAR = 252


def compute_asset_daily_value(df: pd.DataFrame) -> pd.DataFrame:
    """
    Given raw price rows (date, ticker, close, shares), compute each asset's
    market value per day and its weight in the portfolio that day.
    """
    out = df.copy()
    out["market_value"] = out["close"] * out["shares"]
    total_per_day = out.groupby("date")["market_value"].transform("sum")
    out["weight"] = out["market_value"] / total_per_day
    return out[["date", "ticker", "market_value", "weight"]]


def compute_portfolio_value(asset_values: pd.DataFrame) -> pd.Series:
    """Sum asset market values per day to get total portfolio value."""
    return asset_values.groupby("date")["market_value"].sum().sort_index()


def compute_returns(portfolio_value: pd.Series) -> pd.DataFrame:
    """Daily and cumulative returns from a portfolio value series."""
    daily_return = portfolio_value.pct_change()
    cumulative_return = (1 + daily_return.fillna(0)).cumprod() - 1
    return pd.DataFrame({
        "portfolio_value": portfolio_value,
        "daily_return": daily_return,
        "cumulative_return": cumulative_return,
    })


def compute_volatility(daily_return: pd.Series, window: int = 30) -> pd.Series:
    """Rolling annualized volatility (standard deviation of daily returns)."""
    return daily_return.rolling(window).std() * np.sqrt(TRADING_DAYS_PER_YEAR)


def compute_sharpe(daily_return: pd.Series, volatility: pd.Series,
                    risk_free_rate: float = 0.0, window: int = 30) -> pd.Series:
    """
    Rolling annualized Sharpe ratio.
    risk_free_rate is an annualized rate (e.g. 0.04 for 4%).
    """
    annualized_return = daily_return.rolling(window).mean() * TRADING_DAYS_PER_YEAR
    excess_return = annualized_return - risk_free_rate
    with np.errstate(divide="ignore", invalid="ignore"):
        sharpe = excess_return / volatility
    return sharpe.replace([np.inf, -np.inf], np.nan)


def compute_drawdown(portfolio_value: pd.Series) -> pd.Series:
    """Percentage drop from the running peak portfolio value."""
    running_peak = portfolio_value.cummax()
    return portfolio_value / running_peak - 1


def compute_all_metrics(df: pd.DataFrame, risk_free_rate: float = 0.0,
                         window: int = 30) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Full pipeline: raw price rows in, (asset_values, portfolio_metrics) out.
    """
    asset_values = compute_asset_daily_value(df)
    portfolio_value = compute_portfolio_value(asset_values)

    returns_df = compute_returns(portfolio_value)
    returns_df["volatility_30d"] = compute_volatility(returns_df["daily_return"], window)
    returns_df["sharpe_30d"] = compute_sharpe(
        returns_df["daily_return"], returns_df["volatility_30d"], risk_free_rate, window
    )
    returns_df["drawdown"] = compute_drawdown(portfolio_value)
    returns_df = returns_df.reset_index().rename(columns={"index": "date"})

    return asset_values, returns_df


def store_asset_values(asset_values: pd.DataFrame, engine):
    upsert_sql = text("""
        INSERT INTO asset_daily_value (date, ticker, market_value, weight)
        VALUES (:date, :ticker, :market_value, :weight)
        ON CONFLICT (date, ticker)
        DO UPDATE SET market_value = EXCLUDED.market_value,
                      weight = EXCLUDED.weight
    """)
    records = asset_values.to_dict(orient="records")
    with engine.begin() as conn:
        conn.execute(upsert_sql, records)
    print(f"Stored {len(records)} asset-level rows in asset_daily_value.")


def store_portfolio_metrics(metrics_df: pd.DataFrame, engine):
    upsert_sql = text("""
        INSERT INTO portfolio_metrics
            (date, portfolio_value, daily_return, cumulative_return,
             volatility_30d, sharpe_30d, drawdown)
        VALUES
            (:date, :portfolio_value, :daily_return, :cumulative_return,
             :volatility_30d, :sharpe_30d, :drawdown)
        ON CONFLICT (date)
        DO UPDATE SET portfolio_value = EXCLUDED.portfolio_value,
                      daily_return = EXCLUDED.daily_return,
                      cumulative_return = EXCLUDED.cumulative_return,
                      volatility_30d = EXCLUDED.volatility_30d,
                      sharpe_30d = EXCLUDED.sharpe_30d,
                      drawdown = EXCLUDED.drawdown
    """)
    clean = metrics_df.where(pd.notnull(metrics_df), None)
    records = clean.to_dict(orient="records")
    with engine.begin() as conn:
        conn.execute(upsert_sql, records)
    print(f"Stored {len(records)} rows in portfolio_metrics.")


def run(df: pd.DataFrame, engine, risk_free_rate: float = None, window: int = None):
    risk_free_rate = risk_free_rate if risk_free_rate is not None else float(os.getenv("RISK_FREE_RATE", 0.04))
    window = window if window is not None else int(os.getenv("ROLLING_WINDOW_DAYS", 30))

    asset_values, metrics_df = compute_all_metrics(df, risk_free_rate, window)
    store_asset_values(asset_values, engine)
    store_portfolio_metrics(metrics_df, engine)
    return asset_values, metrics_df


if __name__ == "__main__":
    import sys
    from db import get_engine
    from ingest import load_csv

    if len(sys.argv) != 2:
        print("Usage: python metrics.py <path_to_csv>")
        sys.exit(1)

    engine = get_engine()
    df = load_csv(sys.argv[1])
    run(df, engine)
