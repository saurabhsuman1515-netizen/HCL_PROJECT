"""
Employee Attrition Analysis — Single-Command End-to-End Runner
--------------------------------------------------------------
Usage:
    python run.py              # Run full pipeline and launch local dashboard
    python run.py --no-serve   # Run full pipeline without starting HTTP server
    python run.py --regenerate # Force regenerate raw synthetic dataset
"""

from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import socket
import threading
import time
import webbrowser

from src.generate_dataset import generate_raw_dataset
from src.clean_data import clean_dataset
from src.eda_charts import generate_eda_charts
from src.build_notebook import build_and_execute_notebook
from src.sql_pipeline import build_and_query_database
from src.insights_generator import generate_business_insights


def _find_available_port(preferred: int = 8050) -> int:
    for port in range(preferred, preferred + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return 0


class QuietHTTPHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        pass


def run_pipeline(project_root: Path, regenerate: bool = False) -> None:
    raw_csv = project_root / "data" / "raw" / "employee_attrition.csv"
    processed_dir = project_root / "data" / "processed"
    cleaned_csv = processed_dir / "employee_attrition_cleaned.csv"
    charts_dir = project_root / "outputs" / "charts"
    insights_dir = project_root / "outputs" / "insights"
    dashboard_dir = project_root / "dashboard"
    notebook_path = project_root / "notebooks" / "employee_attrition_analysis.ipynb"
    schema_sql = project_root / "sql" / "schema.sql"
    queries_sql = project_root / "sql" / "analysis_queries.sql"
    db_path = project_root / "database" / "employee_attrition.db"

    print("=" * 64)
    print("EMPLOYEE ATTRITION ANALYSIS — END-TO-END ANALYTICS PIPELINE")
    print("=" * 64)

    # 1. Generate synthetic dataset if absent (or --regenerate)
    if regenerate or not raw_csv.exists():
        print("[1/6] Generating synthetic HR dataset (SEED=42)...")
        raw_df = generate_raw_dataset(raw_csv)
        print(f"      -> Saved {len(raw_df):,} raw rows to {raw_csv.relative_to(project_root)}")
    else:
        print(f"[1/6] Using existing raw dataset: {raw_csv.relative_to(project_root)}")

    # 2. Data cleaning & quality report
    print("[2/6] Running Python data-cleaning pipeline...")
    df_clean, quality_report = clean_dataset(raw_csv, processed_dir)
    rc = quality_report["row_counts"]
    print(
        f"      -> Cleaned {rc['raw_rows']:,} raw rows -> {rc['cleaned_rows']:,} unique records "
        f"({rc['duplicates_removed']} duplicates removed, 0 missing cells)"
    )

    # 3. EDA charts
    print("[3/6] Generating Matplotlib & Seaborn EDA visualizations...")
    eda_summary = generate_eda_charts(df_clean, charts_dir)
    print(
        f"      -> Generated {len(eda_summary['charts_generated'])} charts in {charts_dir.relative_to(project_root)}"
    )

    # 4. Jupyter Notebook
    print("[4/6] Building & executing Jupyter Notebook...")
    build_and_execute_notebook(project_root, notebook_path)
    print(f"      -> Executed notebook saved to {notebook_path.relative_to(project_root)}")

    # 5. SQLite database & SQL queries
    print("[5/6] Building SQLite database & verifying SQL queries...")
    sql_results = build_and_query_database(cleaned_csv, schema_sql, queries_sql, db_path)
    q1 = sql_results["Q1"][0]
    print(
        f"      -> SQLite DB ready ({len(sql_results)} queries verified) | "
        f"Attrition: {q1['employees_left']}/{q1['total_employees']} ({q1['attrition_rate_pct']}%)"
    )

    # 6. Dynamic business insights & offline dashboard data
    print("[6/6] Generating dynamic business insights & dashboard payload...")
    insights = generate_business_insights(df_clean, insights_dir, dashboard_dir, quality_report)
    print(
        f"      -> Generated {len(insights['insights'])} insights & "
        f"{len(insights['recommendations'])} HR recommendations"
    )
    print("=" * 64)


def serve_dashboard(project_root: Path, port: int) -> None:
    actual_port = _find_available_port(port)
    handler = partial(QuietHTTPHandler, directory=str(project_root))
    server = ThreadingHTTPServer(("127.0.0.1", actual_port), handler)
    url = f"http://127.0.0.1:{actual_port}/dashboard/index.html"

    print(f"Local Dashboard URL : {url}")
    print("Press Ctrl+C to stop the dashboard server.")

    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down local dashboard server...")
    finally:
        server.shutdown()
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Employee Attrition Analysis Pipeline & Dashboard")
    parser.add_argument("--no-serve", action="store_true", help="Run pipeline without starting HTTP server")
    parser.add_argument("--regenerate", action="store_true", help="Force regenerate raw synthetic dataset")
    parser.add_argument("--port", type=int, default=8050, help="Preferred local server port (default: 8050)")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parent
    run_pipeline(project_root, regenerate=args.regenerate)

    if not args.no_serve:
        serve_dashboard(project_root, args.port)


if __name__ == "__main__":
    main()
