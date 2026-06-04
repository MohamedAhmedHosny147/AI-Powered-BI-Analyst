# backend/analysis.py
# Generates SQL + chart config from a natural language question using Python rules.
# No LLM involved here — fast, deterministic, and accurate.

from __future__ import annotations
import pandas as pd
from backend.config import TABLE_NAME


# Intent helpers

def _is_time_series(q: str) -> bool:
    keywords = ["trend", "monthly", "over time", "by month", "line chart", "across months"]
    return any(k in q for k in keywords)


def _pick_metric(q: str, df: pd.DataFrame, hint: str = "") -> str:
    """Choose the best numeric column to aggregate."""
    numeric = list(df.select_dtypes("number").columns)
    search = f"{q} {hint}".lower()
    for candidate in ["profit", "revenue", "cost", "units_sold", "unit_price"]:
        if candidate in df.columns and candidate.replace("_", " ") in search:
            return candidate
    if "sales" in search and "revenue" in df.columns:
        return "revenue"
    if hint in df.columns:
        return hint
    return "revenue" if "revenue" in df.columns else (numeric[0] if numeric else df.columns[0])


def _pick_groups(q: str, df: pd.DataFrame, hint: str = "") -> list[str]:
    """Decide which columns to GROUP BY."""
    search = f"{q} {hint}".lower()
    groups: list[str] = []

    date_col = next((c for c in df.columns if "date" in c), None)
    if date_col and _is_time_series(search):
        groups.append(f"strftime('%Y-%m', {date_col}) AS month")

    for candidate in ["region", "product", "category"]:
        if candidate in df.columns and candidate in search:
            groups.append(candidate)

    # Default fallback: underperforming → group by product
    if not any(g in groups for g in ["region", "product", "category"]):
        if "underperform" in search and "product" in df.columns:
            groups.append("product")
        else:
            for candidate in ["region", "product", "category"]:
                if candidate in df.columns:
                    groups.append(candidate)
                    break

    return groups


def _pick_chart(q: str, hint: str = "") -> str:
    """Infer the best chart type from the question."""
    search = f"{q} {hint}".lower()
    if "pie" in search or "donut" in search:
        return "pie"
    if _is_time_series(search) or "line" in search:
        return "line"
    if "scatter" in search:
        return "scatter"
    return hint or "bar"


def _where_clause(q: str, df: pd.DataFrame) -> str:
    """Build a WHERE clause for common time filters."""
    date_col = next((c for c in df.columns if "date" in c), None)
    if not date_col:
        return ""
    q = q.lower()
    ranges = {
        ("q4", "2024"): ("2024-10-01", "2025-01-01"),
        ("q3", "2024"): ("2024-07-01", "2024-10-01"),
        ("q2", "2024"): ("2024-04-01", "2024-07-01"),
        ("q1", "2024"): ("2024-01-01", "2024-04-01"),
        ("q4", "2025"): ("2025-10-01", "2026-01-01"),
        ("q3", "2025"): ("2025-07-01", "2025-10-01"),
        ("q2", "2025"): ("2025-04-01", "2025-07-01"),
        ("q1", "2025"): ("2025-01-01", "2025-04-01"),
    }
    for (quarter, year), (start, end) in ranges.items():
        if quarter in q and year in q:
            return f"WHERE {date_col} >= '{start}' AND {date_col} < '{end}'"
    return ""


# Main builder

def build_plan(
    question: str,
    df: pd.DataFrame,
    group_hint: str = "",
    metric_hint: str = "",
    chart_hint: str = "bar",
) -> dict:
    """
    Build a full analysis plan (SQL + chart config) from a natural language question.
    Returns a dict with keys: intent, sql, chart_type, chart_x, chart_y, chart_color.
    """
    metric = _pick_metric(question, df, metric_hint)
    groups = _pick_groups(question, df, group_hint)
    where = _where_clause(question, df)

    # SELECT parts
    select_parts = groups.copy()
    group_parts = ["month" if " AS month" in g else g for g in groups]

    agg_parts = [f"SUM({metric}) AS {metric}"]
    if metric != "revenue" and "revenue" in df.columns:
        agg_parts.append("SUM(revenue) AS revenue")
    if metric != "profit" and "profit" in df.columns:
        agg_parts.append("SUM(profit) AS profit")

    select_sql = ", ".join(select_parts + agg_parts)
    group_sql  = ", ".join(group_parts)

    if group_sql:
        sql = (
            f"SELECT {select_sql} FROM {TABLE_NAME} "
            f"{where} GROUP BY {group_sql} ORDER BY {group_sql}"
        )
    else:
        sql = f"SELECT {', '.join(agg_parts)} FROM {TABLE_NAME} {where}"

    # Chart axes
    x = "month" if any(" AS month" in g for g in groups) else (group_parts[0] if group_parts else metric)
    color_candidates = [g for g in group_parts if g != x]
    chart_type = _pick_chart(question, chart_hint)
    if any(" AS month" in g for g in groups) and chart_type != "pie":
        chart_type = "line"

    return {
        "intent":       f"Analyze {metric} — {question}",
        "sql":          sql,
        "chart_type":   chart_type,
        "chart_x":      x,
        "chart_y":      metric,
        "chart_color":  color_candidates[0] if color_candidates else "",
    }
