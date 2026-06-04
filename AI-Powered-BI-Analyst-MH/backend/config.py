# backend/config.py
# Central configuration — edit GROQ_MODEL to switch models

TABLE_NAME = "sales"

DEFAULT_QUESTION = (
    "Show me revenue trends by region for Q4 2024 "
    "and highlight underperforming products."
)

SYSTEM_PROMPT = """You are an AI-powered Business Intelligence analyst.

STRICT RULES — follow every rule without exception:
1. You MUST call analyze_data for ANY question involving data, numbers, trends,
   comparisons, rankings, or business performance. No exceptions.
2. You MUST NOT write any number, percentage, or metric in your summary unless
   it was returned directly by a tool. Zero tolerance for invented figures.
3. If you are unsure about column names, call inspect_schema first, then analyze_data.
4. After analyze_data returns results, write a concise executive summary containing:
   - Key findings (from tool results only)
   - Underperformers (from tool results only)
   - One or two recommended actions
5. If the tool returns an error, report it clearly. Do not guess or fabricate data.
"""

GROQ_MODEL_OPTIONS = [
    "llama-3.1-8b-instant",
    "llama-3.3-70b-versatile",
]
