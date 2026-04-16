from __future__ import annotations

import asyncio
import json

import requests
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool

from backend.config import ALPHAVANTAGE_API_KEY, EXPENSE_MCP_AUTH_TOKEN, EXPENSE_MCP_URL
from backend.rag import rag_tool

try:
    from fastmcp import Client
except ImportError:  # pragma: no cover - optional dependency
    Client = None


def _normalize_mcp_url(url: str | None) -> str | None:
    if not url:
        return None
    resolved = url.rstrip("/")
    if resolved.endswith("/mcp"):
        return resolved
    return f"{resolved}/mcp"


def _expense_client_error() -> dict:
    if Client is None:
        return {"error": "fastmcp is not installed. Install it with `pip install fastmcp`."}
    if not EXPENSE_MCP_URL:
        return {"error": "EXPENSE_MCP_URL is not configured in the environment."}
    return {}


def _expense_client():
    normalized_url = _normalize_mcp_url(EXPENSE_MCP_URL)
    if EXPENSE_MCP_AUTH_TOKEN:
        return Client(normalized_url, auth=EXPENSE_MCP_AUTH_TOKEN)
    return Client(normalized_url)


async def _call_expense_tool_async(name: str, arguments: dict | None = None):
    client = _expense_client()
    async with client:
        result = await client.call_tool(name, arguments or {})
        return getattr(result, "data", result)


def _call_expense_tool(name: str, arguments: dict | None = None):
    config_error = _expense_client_error()
    if config_error:
        return config_error

    try:
        return asyncio.run(_call_expense_tool_async(name, arguments))
    except Exception as exc:
        return {
            "error": str(exc),
            "tool": name,
            "hint": (
                "Check EXPENSE_MCP_URL and, if your FastMCP Cloud deployment is protected, "
                "set EXPENSE_MCP_AUTH_TOKEN in .env."
            ),
        }


async def _read_expense_resource_async(uri: str):
    client = _expense_client()
    async with client:
        content = await client.read_resource(uri)
        parsed_items: list[dict] = []
        for item in content:
            text = getattr(item, "text", None)
            if text is None:
                continue
            try:
                parsed_items.append(json.loads(text))
            except json.JSONDecodeError:
                parsed_items.append({"text": text})
        return parsed_items


def _read_expense_resource(uri: str):
    config_error = _expense_client_error()
    if config_error:
        return config_error

    try:
        items = asyncio.run(_read_expense_resource_async(uri))
        if len(items) == 1:
            return items[0]
        return items
    except Exception as exc:
        return {
            "error": str(exc),
            "resource": uri,
            "hint": (
                "Check EXPENSE_MCP_URL and, if your FastMCP Cloud deployment is protected, "
                "set EXPENSE_MCP_AUTH_TOKEN in .env."
            ),
        }


@tool
def calculator(first_num: float, second_num: float, operation: str) -> dict:
    """Perform a basic arithmetic operation on two numbers."""
    try:
        if operation == "add":
            result = first_num + second_num
        elif operation == "sub":
            result = first_num - second_num
        elif operation == "mul":
            result = first_num * second_num
        elif operation == "div":
            if second_num == 0:
                return {"error": "Division by zero is not allowed"}
            result = first_num / second_num
        else:
            return {"error": f"Unsupported operation '{operation}'"}

        return {
            "first_num": first_num,
            "second_num": second_num,
            "operation": operation,
            "result": result,
        }
    except Exception as exc:  # pragma: no cover
        return {"error": str(exc)}


@tool
def web_search(query: str) -> dict:
    """Search the web with DuckDuckGo and return the raw result payload."""
    try:
        search_tool = DuckDuckGoSearchRun(region="us-en")
    except ImportError:
        return {
            "error": (
                "duckduckgo-search is not installed. Install it with "
                "`pip install duckduckgo-search` to enable web search."
            ),
            "query": query,
        }

    try:
        return {
            "query": query,
            "results": search_tool.invoke(query),
        }
    except Exception as exc:
        return {"error": str(exc), "query": query}


@tool
def get_stock_price(symbol: str) -> dict:
    """Fetch the latest stock price for a symbol using Alpha Vantage."""
    if not ALPHAVANTAGE_API_KEY:
        return {
            "error": "Missing ALPHAVANTAGE_API_KEY environment variable.",
            "symbol": symbol,
        }

    url = (
        "https://www.alphavantage.co/query"
        f"?function=GLOBAL_QUOTE&symbol={symbol}&apikey={ALPHAVANTAGE_API_KEY}"
    )
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        return {"error": str(exc), "symbol": symbol}


@tool
def add_expense(date: str, amount: float, category: str, subcategory: str = "", note: str = "") -> dict:
    """Add a new expense entry through the remote Expense Tracker MCP server."""
    return _call_expense_tool(
        "add_expense",
        {
            "date": date,
            "amount": amount,
            "category": category,
            "subcategory": subcategory,
            "note": note,
        },
    )


@tool
def list_expenses(start_date: str, end_date: str) -> dict:
    """List expenses from the remote Expense Tracker MCP server for a date range."""
    return {
        "start_date": start_date,
        "end_date": end_date,
        "expenses": _call_expense_tool(
            "list_expenses",
            {
                "start_date": start_date,
                "end_date": end_date,
            },
        ),
    }


@tool
def summarize_expenses(start_date: str, end_date: str, category: str = "") -> dict:
    """Summarize expenses by category through the remote Expense Tracker MCP server."""
    arguments = {
        "start_date": start_date,
        "end_date": end_date,
    }
    if category.strip():
        arguments["category"] = category.strip()

    return {
        "start_date": start_date,
        "end_date": end_date,
        "category": category or None,
        "summary": _call_expense_tool("summarize", arguments),
    }


@tool
def expense_categories() -> dict:
    """Read allowed expense categories from the remote Expense Tracker MCP resource."""
    return {"categories": _read_expense_resource("expense://categories")}


tools = [
    web_search,
    get_stock_price,
    calculator,
    add_expense,
    list_expenses,
    summarize_expenses,
    expense_categories,
    rag_tool,
]
