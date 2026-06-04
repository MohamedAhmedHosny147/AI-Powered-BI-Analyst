[README.md](https://github.com/user-attachments/files/28577442/README.md)
# 🤖 AI-Powered Business Intelligence Analyst

> Transform any business question into SQL queries, interactive charts, and executive reports — powered by LangGraph + Groq.

---

## 📌 Overview

This project is a **multi-tool AI agent** built with LangGraph that allows non-technical business users to query their sales data using plain English. No SQL knowledge required.

**Ask a question like:**
> *"Show me revenue trends by region for Q4 2024 and highlight underperforming products."*

**Get back:**
- ✅ Auto-generated SQL query
- ✅ Interactive Plotly chart
- ✅ KPI metrics (Revenue, Profit, Margin, Top Item)
- ✅ LLM-written executive summary with recommendations

---

## 🏗️ Architecture

```
User Question (Natural Language)
          │
          ▼
┌─────────────────────┐
│   Streamlit UI      │  frontend/app.py
└────────┬────────────┘
         │ question + API key + DataFrame
         ▼
┌─────────────────────┐
│   LangGraph Agent   │  backend/agent.py
│   (Groq LLM)        │
└────────┬────────────┘
         │ decides which tool to call
    ┌────┴────┐
    ▼         ▼
inspect_    analyze_data()
schema()         │
             ┌───┴───────────────┐
             │  analysis.py      │  SQL generation (Python rules)
             │  data.py          │  SQLite in-memory execution
             └───────────────────┘
                     │
                     ▼
         Results → LLM → Executive Summary
                     │
                     ▼
          Chart + KPIs + Report + SQL
```

### Agent Loop (LangGraph)

```
START → agent node → tool call? → YES → tools node → back to agent
                                → NO  → END
```

---

## 📁 Project Structure

```
bi_simple_v2/
│
├── backend/
│   ├── __init__.py
│   ├── agent.py        # LangGraph graph, retry logic, logging
│   ├── analysis.py     # SQL + chart config generator (no LLM)
│   ├── config.py       # Settings, system prompt, model list
│   ├── data.py         # CSV loading, SQL safety, SQLite execution
│   ├── seed.py         # Demo data generator
│   └── tools.py        # LangChain tools (closure-based, thread-safe)
│
├── frontend/
│   ├── __init__.py
│   └── app.py          # Streamlit UI
│
├── sample_sales_data.csv   # Auto-generated demo data
└── requirements.txt
```

---

## ⚙️ Tech Stack

| Layer | Technology |
|---|---|
| Agent Orchestration | LangGraph 0.2 |
| LLM Framework | LangChain + LangChain-Groq |
| LLM | Llama 3.1 8B / Llama 3.3 70B (via Groq API) |
| SQL Engine | SQLite in-memory (via Pandas + SQLAlchemy) |
| Data Analysis | Pandas, NumPy |
| Visualization | Plotly Express |
| Frontend | Streamlit |
| Config | python-dotenv |

---

## 🚀 Quick Start

### 1. Clone the project

```bash
git clone <your-repo-url>
cd bi_simple_v2
```

### 2. Create and activate environment

```bash
conda create -n bi_analyst python=3.11 -y
conda activate bi_analyst
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get a free Groq API key

Go to [console.groq.com](https://console.groq.com) → create account → copy API key.

### 5. Generate demo data

```bash
python -m backend.seed
```

This creates `sample_sales_data.csv` with ~10,000 realistic sales rows spanning 2 years.

### 6. Run the app

```bash
streamlit run frontend/app.py
```

Open your browser at **http://localhost:8501**

---

## 🔑 Configuration

Paste your Groq API key in the sidebar, or set it as an environment variable:

```bash
# Windows
set GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx

# Mac/Linux
export GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx
```

You can also create a `.env` file in the project root:

```
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx
```

---

## 💬 Example Questions

| Question | Chart Type |
|---|---|
| Show me revenue trends by region for Q4 2024 | Line |
| Which products are underperforming? | Bar |
| Compare profit by category | Bar |
| Show total revenue by region | Bar |
| Monthly sales trend for 2024 | Line |
| Show profit distribution by category as pie chart | Pie |
| Top 5 products by revenue | Bar |

---

## 🧠 How It Works

### 1. Query Understanding (LLM)
The Groq LLM receives the user's question with a strict system prompt that forces it to call `analyze_data` — it cannot answer without real data.

### 2. SQL Generation (Python Rules — No LLM)
`analysis.py` translates the question into SQL using keyword matching:
- Detects time ranges → adds `WHERE date >= ...`
- Detects grouping intent → adds `GROUP BY region/product/category`
- Detects trend keywords → switches to line chart
- Always adds `LIMIT 1000` for safety

### 3. Execution (SQLite in-memory)
The CSV is loaded into a temporary SQLite database, the SQL runs, and results come back as a Pandas DataFrame — no database server needed.

### 4. Report Generation (LLM)
The LLM receives the tool results and writes a concise executive summary with key findings, underperformers, and recommended actions — using only numbers from the tool output.

---

## 🔒 Security Features

- **SELECT-only queries** — INSERT, UPDATE, DELETE, DROP are all blocked
- **Automatic LIMIT 1000** — prevents fetching millions of rows
- **No global state** — DataFrame passed via closure, thread-safe for multi-user Streamlit
- **API key** — never logged or stored

---

## ♻️ Retry & Error Handling

The agent automatically retries **once** if:
- The LLM fails to call `analyze_data`
- The tool returns an error payload

If both attempts fail, a clear error message is shown to the user instead of a crash.

---

## 📊 Demo Dataset Schema

The generated `sample_sales_data.csv` contains:

| Column | Type | Description |
|---|---|---|
| date | DATE | Transaction date |
| region | TEXT | North / South / East / West / Central |
| product | TEXT | Product name |
| category | TEXT | Electronics / Clothing / Food / Books / Sports |
| quantity | INT | Units sold |
| unit_price | FLOAT | Price per unit |
| discount | FLOAT | Discount applied (0–0.15) |
| revenue | FLOAT | Total revenue after discount |
| profit | FLOAT | Revenue minus cost |

---

## 📦 Requirements

```
langchain==0.3.7
langchain-core==0.3.29
langchain-groq==0.2.3
langgraph==0.2.38
pandas==2.2.3
numpy==1.26.4
plotly==5.24.1
streamlit==1.39.0
python-dotenv==1.0.1
```

---

## 🙌 Credits

Built as part of the **Next Academy AI Engineering Course** — Week 10 exercises.

Inspired by the Financial Agent project by Eng. Nader.
