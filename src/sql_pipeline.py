"""
SQLite Database & Analytical Query Pipeline
-------------------------------------------
Creates database/employee_attrition.db from sql/schema.sql and loads
data/processed/employee_attrition_cleaned.csv, then executes all named queries
in sql/analysis_queries.sql and returns structured results for parity checks.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any
import pandas as pd


def parse_named_queries(sql_path: Path) -> dict[str, str]:
    """Parse `-- [Q#] Title` blocks from analysis_queries.sql."""
    text = sql_path.read_text(encoding="utf-8")
    pattern = re.compile(r"--\s*\[(Q\d+)\]\s*(.+)")
    matches = list(pattern.finditer(text))
    queries: dict[str, str] = {}
    for i, match in enumerate(matches):
        q_id = match.group(1)
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sql_body = text[start:end].strip().rstrip(";") + ";"
        queries[q_id] = sql_body
    return queries


def build_and_query_database(
    cleaned_csv: Path,
    schema_sql: Path,
    queries_sql: Path,
    db_path: Path,
) -> dict[str, list[dict[str, Any]]]:
    """Build SQLite DB, load cleaned CSV, and execute all analytical SQL queries."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    df = pd.read_csv(cleaned_csv)
    schema_text = schema_sql.read_text(encoding="utf-8")
    named_queries = parse_named_queries(queries_sql)

    results: dict[str, list[dict[str, Any]]] = {}
    with sqlite3.connect(db_path) as conn:
        conn.executescript(schema_text)
        df.to_sql("employees", conn, if_exists="append", index=False)
        conn.commit()

        for q_id, sql_stmt in named_queries.items():
            res_df = pd.read_sql_query(sql_stmt, conn)
            results[q_id] = res_df.to_dict(orient="records")

    return results


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    res = build_and_query_database(
        cleaned_csv=root / "data" / "processed" / "employee_attrition_cleaned.csv",
        schema_sql=root / "sql" / "schema.sql",
        queries_sql=root / "sql" / "analysis_queries.sql",
        db_path=root / "database" / "employee_attrition.db",
    )
    print(f"SQLite DB built & {len(res)} queries executed successfully.")
    print("Q1 Overall Attrition:", res["Q1"])
