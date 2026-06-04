# frontend/app.py
# Streamlit UI — clean and simple, same style as the Nader reference project.

# from __future__ import annotations
import sys
from pathlib import Path

# Add project root to path so 'backend' package is importable
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import os
import plotly.express as px
import streamlit as st
from backend.agent import run_agent
from backend.config import DEFAULT_QUESTION, GROQ_MODEL_OPTIONS
from backend.data import load_csv_file, load_csv_upload

# Page setup
st.set_page_config(page_title="BI Analyst Agent", layout="wide")
st.title("🤖 AI-Powered Business Intelligence Analyst")

SAMPLE_CSV = Path(__file__).resolve().parents[1] / "sample_sales_data.csv"

# Sidebar
with st.sidebar:
    st.header("⚙️ Settings")

    api_key = st.text_input(
        "Groq API Key",
        type="password",
        value=os.getenv("GROQ_API_KEY", ""),
        help="Get a free key at console.groq.com",
    )

    model = st.selectbox("Model", GROQ_MODEL_OPTIONS)

    uploaded = st.file_uploader("Upload your CSV", type=["csv"])
    st.caption("No upload needed — demo data is included.")

# Load data
if uploaded:
    df = load_csv_upload(uploaded)
else:
    if not SAMPLE_CSV.exists():
        st.warning("Demo data not found. Run:  python -m backend.seed")
        st.stop()
    df = load_csv_file(SAMPLE_CSV)

# Question input 
question = st.text_area("💬 Business question", value=DEFAULT_QUESTION, height=80)

col_run, col_dl = st.columns([0.7, 0.3])
with col_run:
    run = st.button("🚀 Analyze", type="primary", use_container_width=True)
with col_dl:
    st.download_button(
        "⬇️ Download data",
        data=df.to_csv(index=False),
        file_name="bi_data.csv",
        mime="text/csv",
        use_container_width=True,
    )

# Data preview (collapsed by default)
with st.expander("📋 Data preview", expanded=False):
    st.dataframe(df, use_container_width=True)

# Run agent
if not run:
    st.stop()

if not api_key.strip():
    st.error("Please enter your Groq API key in the sidebar.")
    st.stop()

if not question.strip():
    st.warning("Please enter a business question.")
    st.stop()

with st.status("🤖 Agent is thinking...", expanded=True) as status:
    st.write("Sending question to Groq...")
    st.write("LLM deciding which tools to call...")
    st.write("Running analysis and building report...")
    try:
        output = run_agent(
            question=question.strip(),
            api_key=api_key.strip(),
            model=model,
            df=df,
        )
        status.update(label="✅ Analysis complete!", state="complete")
    except Exception as exc:
        status.update(label="❌ Failed", state="error")
        st.error(str(exc))
        st.stop()

# KPI metrics
kpis = output["kpis"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("💰 Revenue",      f"${kpis.get('total_revenue', 0):,.0f}")
c2.metric("📈 Profit",       f"${kpis.get('total_profit', 0):,.0f}")
c3.metric("📊 Margin",       f"{kpis.get('profit_margin', 0):.1%}")
c4.metric("🏆 Top Item",     kpis.get("top_item", "—"))

# Executive report
st.subheader("📝 Executive Summary")
st.markdown(output["report"])

# Tool trace (collapsed) 
if output.get("tool_trace"):
    with st.expander("🔧 Tool calls", expanded=False):
        for step in output["tool_trace"]:
            st.write(step)

# Chart
plan = output["plan"]
result_df = output["result_df"]

if not result_df.empty:
    x = plan["chart_x"] if plan["chart_x"] in result_df.columns else result_df.columns[0]
    numeric = list(result_df.select_dtypes("number").columns)
    y = plan["chart_y"] if plan["chart_y"] in result_df.columns else (numeric[0] if numeric else result_df.columns[-1])
    color = plan["chart_color"] if plan["chart_color"] in result_df.columns else None

    chart_type = plan["chart_type"].lower()
    if chart_type == "line":
        fig = px.line(result_df, x=x, y=y, color=color, markers=True)
    elif chart_type == "pie":
        fig = px.pie(result_df, names=x, values=y)
    elif chart_type == "scatter":
        fig = px.scatter(result_df, x=x, y=y, color=color)
    else:
        fig = px.bar(result_df, x=x, y=y, color=color)

    st.plotly_chart(fig, use_container_width=True)

# SQL + data table
with st.expander("🗄️ SQL & Results", expanded=True):
    st.code(output["sql"], language="sql")
    st.dataframe(result_df, use_container_width=True)
