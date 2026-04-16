from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent
STORAGE_DIR = BACKEND_DIR / "uploads"
DB_PATH = PROJECT_ROOT / "chatbot.db"
THREAD_REGISTRY_PATH = STORAGE_DIR / "threads.json"

MODEL_NAME = "gpt-4o-mini"
EMBEDDING_MODEL = "text-embedding-3-small"
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
]

ALPHAVANTAGE_API_KEY = os.getenv("ALPHAVANTAGE_API_KEY") or os.getenv("ALPHA_VANTAGE_API_KEY")
POSTGRES_STORE_URI = os.getenv("POSTGRES_STORE_URI")
DEFAULT_USER_ID = os.getenv("DEFAULT_USER_ID", "local-user")
EXPENSE_MCP_URL = os.getenv("EXPENSE_MCP_URL")
EXPENSE_MCP_AUTH_TOKEN = os.getenv("EXPENSE_MCP_AUTH_TOKEN")

STORAGE_DIR.mkdir(parents=True, exist_ok=True)
