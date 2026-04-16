from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage

from backend.graph import chatbot, checkpointer
from backend.memory import get_user_memories, resolve_user_id
from backend.rag import thread_document_metadata, thread_has_document
from backend.storage import load_thread_registry, register_thread


def _stringify_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                text = item.get("text")
                if text:
                    parts.append(str(text))
            else:
                parts.append(str(item))
        return "\n".join(part for part in parts if part).strip()
    if content is None:
        return ""
    return str(content)


def serialize_message(message: BaseMessage) -> dict | None:
    content = _stringify_content(message.content)

    if isinstance(message, HumanMessage):
        return {"role": "user", "content": content}
    if isinstance(message, AIMessage):
        return {"role": "assistant", "content": content} if content.strip() else None
    if isinstance(message, ToolMessage):
        return None
    return None


def get_thread_messages(thread_id: str) -> list[dict]:
    state = chatbot.get_state(config={"configurable": {"thread_id": str(thread_id)}})
    messages = state.values.get("messages", [])
    serialized = [serialize_message(message) for message in messages]
    return [message for message in serialized if message is not None]


def chat_with_thread(thread_id: str, user_input: str, user_id: str | None = None) -> dict:
    resolved_thread_id = register_thread(thread_id)
    resolved_user_id = resolve_user_id(user_id)
    config = {
        "configurable": {"thread_id": resolved_thread_id, "user_id": resolved_user_id},
        "metadata": {"thread_id": resolved_thread_id, "user_id": resolved_user_id},
        "run_name": "chat_turn",
    }

    chatbot.invoke({"messages": [HumanMessage(content=user_input)]}, config=config)
    messages = get_thread_messages(resolved_thread_id)
    assistant_reply = next(
        (message["content"] for message in reversed(messages) if message["role"] == "assistant"),
        "",
    )
    return {
        "thread_id": resolved_thread_id,
        "user_id": resolved_user_id,
        "reply": assistant_reply,
        "messages": messages,
        "document": thread_document_metadata(resolved_thread_id) or None,
        "memories": get_user_memories(resolved_user_id),
    }


def list_threads() -> list[dict]:
    registry = load_thread_registry()
    thread_ids = set(registry.keys())

    for checkpoint in checkpointer.list(None):
        configurable = checkpoint.config.get("configurable", {})
        thread_id = configurable.get("thread_id")
        if thread_id:
            thread_ids.add(str(thread_id))

    summaries: list[dict] = []
    for thread_id in sorted(thread_ids, reverse=True):
        entry = registry.get(thread_id, {})
        summaries.append(
            {
                "thread_id": thread_id,
                "created_at": entry.get("created_at"),
                "document": thread_document_metadata(thread_id) or None,
                "has_document": thread_has_document(thread_id),
            }
        )

    summaries.sort(key=lambda item: item.get("created_at") or "", reverse=True)
    return summaries


def get_thread_detail(thread_id: str) -> dict:
    resolved_thread_id = register_thread(thread_id)
    return {
        "thread_id": resolved_thread_id,
        "messages": get_thread_messages(resolved_thread_id),
        "document": thread_document_metadata(resolved_thread_id) or None,
        "has_document": thread_has_document(resolved_thread_id),
    }


def get_user_memory_profile(user_id: str | None) -> dict:
    resolved_user_id = resolve_user_id(user_id)
    return {
        "user_id": resolved_user_id,
        "memories": get_user_memories(resolved_user_id),
    }
