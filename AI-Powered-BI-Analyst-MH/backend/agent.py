# backend/agent.py
# LangGraph agent: one LLM node + one ToolNode, looping until done.
# Includes: structured logging, one retry on analyze_data failure,
# and clear error messages instead of hard crashes.

from __future__ import annotations
import json
import logging
import sys
from typing import Any
import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from backend.config import SYSTEM_PROMPT
from backend.tools import make_tools

# Logger setup
# Simple stdout logger — no file rotation needed for this project.
logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("bi_agent")


# Routing

def _should_continue(state: MessagesState) -> str:
    """Route to tools if the last message has tool calls, else END."""
    last = state["messages"][-1]
    return "tools" if getattr(last, "tool_calls", None) else END


# Single attempt

def _run_once(question: str, llm, tools: list) -> dict[str, Any]:
    """
    Build and invoke the LangGraph graph once.
    Returns parsed output dict, or raises ValueError if analyze_data
    was not called or returned an error payload.
    """
    def call_model(state: MessagesState):
        return {"messages": [llm.invoke(state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", _should_continue)
    graph.add_edge("tools", "agent")
    app = graph.compile()

    result = app.invoke({
        "messages": [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=question),
        ]
    })

    # Parse message history
    tool_payload: dict | None = None
    tool_trace:   list[str]   = []
    report = ""

    for msg in result["messages"]:
        for call in getattr(msg, "tool_calls", None) or []:
            name = call.get("name", "unknown")
            log.info("Tool called: %s", name)
            tool_trace.append(f"🔧 Called: {name}")

        if getattr(msg, "type", "") == "tool":
            log.info("Tool executed: %s", msg.name)
            tool_trace.append(f"✅ Executed: {msg.name}")
            if msg.name == "analyze_data":
                tool_payload = json.loads(msg.content)

        if (getattr(msg, "type", "") == "ai"
                and not getattr(msg, "tool_calls", None)
                and msg.content):
            report = str(msg.content)

    # Detect missing tool call
    if tool_payload is None:
        raise ValueError("analyze_data was not called. Try a stronger model.")

    # Detect tool-level error returned as JSON
    if "error" in tool_payload:
        raise ValueError(f"Tool error: {tool_payload['error']}")

    return {
        "tool_payload": tool_payload,
        "tool_trace":   tool_trace,
        "report":       report,
    }


# Main runner (with one retry)

def run_agent(question: str, api_key: str, model: str, df: pd.DataFrame) -> dict[str, Any]:
    """
    Run the full BI pipeline for one question.
    Retries once if the first attempt fails to call analyze_data.
    Returns a dict with: plan, sql, result_df, kpis, report, tool_trace.
    Raises a user-friendly RuntimeError on complete failure instead of crashing.
    """
    if not api_key.strip():
        raise ValueError("Groq API key is required.")

    log.info("User question: %s", question)

    # Tools are created with df bound in closure — no global state
    tools = make_tools(df)
    llm   = ChatGroq(groq_api_key=api_key, model=model, temperature=0).bind_tools(tools)

    last_error: str = ""

    for attempt in range(1, 3):   # max 2 attempts (original + 1 retry)
        try:
            log.info("Attempt %d/2 starting", attempt)
            outcome = _run_once(question, llm, tools)
            log.info("Attempt %d succeeded", attempt)
            break
        except ValueError as exc:
            last_error = str(exc)
            log.warning("Attempt %d failed: %s", attempt, last_error)
            if attempt == 2:
                # Both attempts failed — return a safe error result
                log.error("All attempts failed. Last error: %s", last_error)
                raise RuntimeError(
                    f"Analysis failed after 2 attempts. Reason: {last_error}\n"
                    "Try rephrasing your question or selecting a more powerful model."
                )

    tool_payload = outcome["tool_payload"]
    result_df    = pd.DataFrame(tool_payload.get("rows", []))

    log.info("SQL generated: %s", tool_payload.get("sql", ""))
    log.info("Rows returned: %d", len(result_df))

    return {
        "plan": {
            "intent":      tool_payload.get("intent", ""),
            "sql":         tool_payload["sql"],
            "chart_type":  tool_payload.get("chart_type", "bar"),
            "chart_x":     tool_payload.get("chart_x", ""),
            "chart_y":     tool_payload.get("chart_y", ""),
            "chart_color": tool_payload.get("chart_color", ""),
        },
        "sql":        tool_payload["sql"],
        "result_df":  result_df,
        "kpis":       tool_payload.get("kpis", {}),
        "report":     outcome["report"],
        "tool_trace": outcome["tool_trace"],
    }
