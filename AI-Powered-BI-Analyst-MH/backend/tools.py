# backend/tools.py
# Two LangChain tools the LLM can call:
#   1. inspect_schema  — understand the dataset columns
#   2. analyze_data    — run a BI analysis and return results
#
# Tools are created via make_tools(df) — no global state needed.
# The dataframe is captured in a closure, which is thread-safe for Streamlit.

from __future__ import annotations
import json
import pandas as pd
from langchain_core.tools import tool
from backend.analysis import build_plan
from backend.data import describe_schema, run_sql, sanitize_sql, summarize


def make_tools(df: pd.DataFrame) -> list:
    """
    Build and return both tools with df bound via closure.
    Call once per agent run — avoids all global state.
    """

    @tool
    def inspect_schema() -> str:
        """Inspect the loaded business dataset — columns, types, and sample rows."""
        return describe_schema(df)

    @tool
    def analyze_data(
        question: str,
        group_by: str = "",
        metric: str = "",
        chart_type: str = "bar",
    ) -> str:
        """
        Analyse business data and return rows, SQL, chart config, and KPIs.
        Do NOT write SQL yourself — just pass the question and optional hints.
        """
        try:
            plan     = build_plan(question, df, group_hint=group_by,
                                  metric_hint=metric, chart_hint=chart_type)
            safe_sql = sanitize_sql(plan["sql"])
            result   = run_sql(df, safe_sql)
            kpis     = summarize(result, df)

            payload = {
                "intent":      plan["intent"],
                "sql":         safe_sql,
                "chart_type":  plan["chart_type"],
                "chart_x":     plan["chart_x"],
                "chart_y":     plan["chart_y"],
                "chart_color": plan["chart_color"],
                "kpis": {
                    "total_revenue": kpis.total_revenue,
                    "total_profit":  kpis.total_profit,
                    "profit_margin": kpis.profit_margin,
                    "rows_returned": kpis.rows_returned,
                    "top_item":      kpis.top_item,
                    "weak_item":     kpis.weak_item,
                },
                "rows": result.to_dict(orient="records"),
            }
            return json.dumps(payload, default=str)

        except Exception as exc:
            # Return error as JSON so the LLM can report it gracefully
            return json.dumps({"error": str(exc)})

    return [inspect_schema, analyze_data]
