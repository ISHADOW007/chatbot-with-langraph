from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from backend.config import THREAD_REGISTRY_PATH, STORAGE_DIR


def thread_pdf_path(thread_id: str) -> Path:
    return STORAGE_DIR / f"{thread_id}.pdf"


def thread_metadata_path(thread_id: str) -> Path:
    return STORAGE_DIR / f"{thread_id}.json"


def load_json_file(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def write_json_file(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_thread_registry() -> dict:
    return load_json_file(THREAD_REGISTRY_PATH)


def save_thread_registry(registry: dict) -> None:
    write_json_file(THREAD_REGISTRY_PATH, registry)


def register_thread(thread_id: str | None = None) -> str:
    resolved_thread_id = str(thread_id or uuid.uuid4())
    registry = load_thread_registry()

    if resolved_thread_id not in registry:
        registry[resolved_thread_id] = {
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        save_thread_registry(registry)

    return resolved_thread_id
