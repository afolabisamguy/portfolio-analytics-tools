"""
ingest.py
Reads a daily price CSV (columns: date, ticker, close, shares) and loads it
into the raw_prices table. Uses an upsert so re-running on the same file,
or a file with a corrected day's prices, is safe.
"""

import pandas as pd
from sqlalchemy import text

REQUIRED_COLUMNS = {"date", "ticker", "close", "shares"}


def load_csv(path: str) -> pd.DataFrame:
    """Read and validate the input CSV."""
    df = pd.read_csv(path)

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {missing}")

    df["date"] = pd.to_datetime(df["date"]).dt.date
    df["close"] = df["close"].astype(float)
    df["shares"] = df["shares"].astype(float)

    if df["close"].le(0).any():
        raise ValueError("Found non-positive close prices in CSV.")

    df = df.dropna(subset=["date", "ticker", "close", "shares"])
    df = df.sort_values(["date", "ticker"]).reset_index(drop=True)
    return df


def write_to_db(df: pd.DataFrame, engine) -> int:
    """Upsert rows into raw_prices. Returns the number of rows processed."""
    upsert_sql = text("""
        INSERT INTO raw_prices (date, ticker, close, shares)
        VALUES (:date, :ticker, :close, :shares)
        ON CONFLICT (date, ticker)
        DO UPDATE SET close = EXCLUDED.close,
                      shares = EXCLUDED.shares,
                      loaded_at = now()
    """)
    records = df.to_dict(orient="records")
    with engine.begin() as conn:
        conn.execute(upsert_sql, records)
    return len(records)


def run(csv_path: str, engine):
    df = load_csv(csv_path)
    n = write_to_db(df, engine)
    print(f"Ingested {n} rows from {csv_path} into raw_prices.")
    return df


if __name__ == "__main__":
    import sys
    from db import get_engine

    if len(sys.argv) != 2:
        print("Usage: python ingest.py <path_to_csv>")
        sys.exit(1)

    run(sys.argv[1], get_engine())
