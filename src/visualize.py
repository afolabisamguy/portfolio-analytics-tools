"""
visualize.py
Builds three interactive Plotly views and saves them as standalone HTML files:
    1. Portfolio performance over time (value + cumulative return)
    2. Asset allocation (latest weights, pie chart)
    3. Drawdown periods (underwater equity chart)

Each function accepts plain DataFrames so it can run directly off metrics.py
output without a live database connection.
"""

from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"


def plot_performance(metrics_df: pd.DataFrame, out_path: Path = None) -> Path:
    """Line chart: portfolio value on primary axis, cumulative return on secondary."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Scatter(x=metrics_df["date"], y=metrics_df["portfolio_value"],
                   name="Portfolio Value", line=dict(color="#1f77b4", width=2)),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=metrics_df["date"], y=metrics_df["cumulative_return"] * 100,
                   name="Cumulative Return (%)", line=dict(color="#2ca02c", width=2, dash="dot")),
        secondary_y=True,
    )

    fig.update_layout(
        title="Portfolio Performance Over Time",
        hovermode="x unified",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_yaxes(title_text="Portfolio Value ($)", secondary_y=False)
    fig.update_yaxes(title_text="Cumulative Return (%)", secondary_y=True)

    out_path = out_path or OUTPUT_DIR / "performance.html"
    fig.write_html(out_path)
    return out_path


def plot_allocation(asset_values: pd.DataFrame, as_of_date=None, out_path: Path = None) -> Path:
    """Pie chart of asset allocation weights as of a given date (defaults to latest)."""
    as_of_date = as_of_date or asset_values["date"].max()
    snapshot = asset_values[asset_values["date"] == as_of_date]

    fig = go.Figure(data=[go.Pie(
        labels=snapshot["ticker"],
        values=snapshot["market_value"],
        hole=0.4,
        textinfo="label+percent",
    )])
    fig.update_layout(
        title=f"Asset Allocation as of {as_of_date}",
        template="plotly_white",
    )

    out_path = out_path or OUTPUT_DIR / "allocation.html"
    fig.write_html(out_path)
    return out_path


def plot_drawdown(metrics_df: pd.DataFrame, out_path: Path = None) -> Path:
    """Underwater equity chart showing drawdown periods over time."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=metrics_df["date"],
        y=metrics_df["drawdown"] * 100,
        fill="tozeroy",
        name="Drawdown (%)",
        line=dict(color="#d62728"),
    ))
    fig.update_layout(
        title="Portfolio Drawdown Periods",
        yaxis_title="Drawdown (%)",
        template="plotly_white",
        hovermode="x unified",
    )

    out_path = out_path or OUTPUT_DIR / "drawdown.html"
    fig.write_html(out_path)
    return out_path


def build_all(asset_values: pd.DataFrame, metrics_df: pd.DataFrame):
    OUTPUT_DIR.mkdir(exist_ok=True)
    paths = [
        plot_performance(metrics_df),
        plot_allocation(asset_values),
        plot_drawdown(metrics_df),
    ]
    for p in paths:
        print(f"Saved {p}")
    return paths


if __name__ == "__main__":
    import sys
    from db import get_engine
    from ingest import load_csv
    from metrics import compute_all_metrics

    if len(sys.argv) != 2:
        print("Usage: python visualize.py <path_to_csv>")
        sys.exit(1)

    df = load_csv(sys.argv[1])
    asset_values, metrics_df = compute_all_metrics(df)
    build_all(asset_values, metrics_df)
