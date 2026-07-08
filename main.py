"""
main.py
CLI entry point for the portfolio analytics pipeline.

Usage:
    python main.py init                       # create DB schema
    python main.py ingest data/prices.csv      # load a CSV into raw_prices
    python main.py compute data/prices.csv     # compute + store metrics
    python main.py visualize data/prices.csv   # build interactive HTML charts
    python main.py all data/prices.csv         # run the full pipeline
"""

import argparse
import sys

sys.path.insert(0, "src")

from db import get_engine, init_schema
from ingest import load_csv, write_to_db
from metrics import compute_all_metrics, store_asset_values, store_portfolio_metrics
from visualize import build_all


def cmd_init(args, engine):
    init_schema(engine)


def cmd_ingest(args, engine):
    df = load_csv(args.csv_path)
    n = write_to_db(df, engine)
    print(f"Ingested {n} rows.")


def cmd_compute(args, engine):
    df = load_csv(args.csv_path)
    asset_values, metrics_df = compute_all_metrics(df)
    store_asset_values(asset_values, engine)
    store_portfolio_metrics(metrics_df, engine)


def cmd_visualize(args, engine):
    df = load_csv(args.csv_path)
    asset_values, metrics_df = compute_all_metrics(df)
    build_all(asset_values, metrics_df)


def cmd_all(args, engine):
    init_schema(engine)
    df = load_csv(args.csv_path)
    write_to_db(df, engine)
    asset_values, metrics_df = compute_all_metrics(df)
    store_asset_values(asset_values, engine)
    store_portfolio_metrics(metrics_df, engine)
    build_all(asset_values, metrics_df)
    print("Pipeline complete. Open the files in output/ to view the dashboard.")


def main():
    parser = argparse.ArgumentParser(description="Portfolio analytics pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Create database schema")

    p_ingest = sub.add_parser("ingest", help="Load a CSV into raw_prices")
    p_ingest.add_argument("csv_path")

    p_compute = sub.add_parser("compute", help="Compute and store portfolio metrics")
    p_compute.add_argument("csv_path")

    p_viz = sub.add_parser("visualize", help="Build interactive HTML charts")
    p_viz.add_argument("csv_path")

    p_all = sub.add_parser("all", help="Run the full pipeline end to end")
    p_all.add_argument("csv_path")

    args = parser.parse_args()
    engine = get_engine()

    dispatch = {
        "init": cmd_init,
        "ingest": cmd_ingest,
        "compute": cmd_compute,
        "visualize": cmd_visualize,
        "all": cmd_all,
    }
    dispatch[args.command](args, engine)


if __name__ == "__main__":
    main()
