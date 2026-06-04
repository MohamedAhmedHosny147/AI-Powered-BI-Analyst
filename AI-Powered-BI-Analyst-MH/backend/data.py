# backend/data.py
# All data operations: load CSV, clean columns, run SQL, summarise results.

from __future__ import annotations
import re
import sqlite3
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
import pandas as pd
from backend.config import TABLE_NAME


# Column cleaning

def clean_col(name: str) -> str:
    """Normalise a column name to snake_case safe for SQL."""
    name = re.sub(r"[^0-9a-zA-Z_]+", "_", name.strip().lower())
    name = re.sub(r"_+", "_", name).strip("_")
    return name or "col"


def normalize_df(df: pd.DataFrame) -> pd.DataFrame:
    """Clean column names and parse date columns."""
    df = df.copy()
    df.columns = [clean_col(c) for c in df.columns]
    for col in df.columns:
        if "date" in col:
            parsed = pd.to_datetime(df[col], errors="coerce")
            if parsed.notna().any():
                df[col] = parsed
    return df


# CSV loading

def load_csv_file(path: str | Path) -> pd.DataFrame:
    return normalize_df(pd.read_csv(path))


def load_csv_upload(uploaded_file) -> pd.DataFrame:
    raw = uploaded_file.getvalue().decode("utf-8")
    return normalize_df(pd.read_csv(StringIO(raw)))


# Schema description for the LLM

def describe_schema(df: pd.DataFrame) -> str:
    """Return a compact schema string the LLM can read."""
    lines = [f"Table: {TABLE_NAME}", "Columns:"]
    for col, dtype in df.dtypes.items():
        lines.append(f"  - {col} ({dtype})")
    lines.append("Sample (5 rows):")
    lines.append(df.head(5).to_csv(index=False))
    return "\n".join(lines)


# SQL safety

def sanitize_sql(sql: str) -> str:
    """Strip fences, enforce SELECT-only, and add LIMIT 1000 if missing."""
    sql = sql.strip().strip("`")
    sql = re.sub(r"^sql\s*", "", sql, flags=re.IGNORECASE).strip()
    if not re.match(r"^\s*select\b", sql, re.IGNORECASE):
        raise ValueError("Only SELECT queries are allowed.")
    blocked = r"\b(insert|update|delete|drop|alter|create|truncate|attach|pragma)\b"
    if re.search(blocked, sql, re.IGNORECASE):
        raise ValueError("Unsafe SQL keyword detected.")
    sql = sql.rstrip(";")
    # Automatically cap results to prevent fetching millions of rows
    if not re.search(r"\blimit\b", sql, re.IGNORECASE):
        sql = f"{sql} LIMIT 1000"
    return sql


# Query execution

def run_sql(df: pd.DataFrame, sql: str) -> pd.DataFrame:
    """Execute SQL against the dataframe using an in-memory SQLite database."""
    conn = sqlite3.connect(":memory:")
    try:
        # Convert datetime columns to strings for SQLite compatibility
        sql_df = df.copy()
        for col in sql_df.select_dtypes(include=["datetime64[ns]"]).columns:
            sql_df[col] = sql_df[col].dt.strftime("%Y-%m-%d")
        sql_df.to_sql(TABLE_NAME, conn, index=False, if_exists="replace")
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


# Result summary

@dataclass
class Summary:
    total_revenue: float
    total_profit: float
    profit_margin: float
    rows_returned: int
    top_item: str
    weak_item: str


def summarize(result_df: pd.DataFrame, source_df: pd.DataFrame) -> Summary:
    """Compute KPI metrics from the query result."""
    numeric = list(result_df.select_dtypes("number").columns)
    rev_col = "revenue" if "revenue" in numeric else (numeric[0] if numeric else None)
    prof_col = "profit" if "profit" in numeric else None
    dim_cols = [c for c in result_df.columns if c not in numeric]
    dim = dim_cols[-1] if dim_cols else (result_df.columns[0] if len(result_df.columns) else "")

    total_rev = float(result_df[rev_col].sum()) if rev_col else 0.0
    total_prof = float(result_df[prof_col].sum()) if prof_col else 0.0

    # Fall back to full dataset totals if result is aggregated
    if total_rev == 0 and "revenue" in source_df.columns:
        total_rev = float(pd.to_numeric(source_df["revenue"], errors="coerce").sum())
    if total_prof == 0 and "profit" in source_df.columns:
        total_prof = float(pd.to_numeric(source_df["profit"], errors="coerce").sum())

    margin = total_prof / total_rev if total_rev else 0.0

    top_item = weak_item = "n/a"
    if rev_col and dim in result_df.columns:
        grouped = result_df.groupby(dim, dropna=False)[rev_col].sum().sort_values()
        if not grouped.empty:
            weak_item = str(grouped.index[0])
            top_item = str(grouped.index[-1])

    return Summary(total_rev, total_prof, margin, len(result_df), top_item, weak_item)
