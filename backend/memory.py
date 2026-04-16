from __future__ import annotations

import atexit
import uuid
from contextlib import ExitStack

from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langgraph.store.base import BaseStore

from backend.config import DEFAULT_USER_ID, MODEL_NAME, POSTGRES_STORE_URI

try:
    from langgraph.store.postgres import PostgresStore
except ImportError:  # pragma: no cover - optional dependency
    PostgresStore = None

SYSTEM_PROMPT_TEMPLATE = """You are a helpful assistant with both short-term and long-term memory.

Use short-term memory from the current thread to stay coherent in the conversation.
Use long-term memory only when it helps personalize the response with facts the user has previously shared.

Long-term user memory:
{user_details_content}

Only rely on remembered details that are explicitly stored here. Do not invent personal facts.
"""

MEMORY_PROMPT = """You are responsible for maintaining useful long-term user memory.

CURRENT USER DETAILS:
{user_details_content}

TASK:
- Review the user's latest message.
- Extract stable user details worth remembering long-term.
- Good examples: name, role, preferences, recurring projects, long-term goals, preferred tools.
- Do not store temporary requests unless they clearly represent an ongoing preference or project.
- Mark a memory as new only if it adds meaningfully new information.
- Keep each memory short and atomic.
- No speculation.
"""


class MemoryItem(BaseModel):
    text: str = Field(description="Atomic user memory")
    is_new: bool = Field(description="True if new, false if duplicate")


class MemoryDecision(BaseModel):
    should_write: bool
    memories: list[MemoryItem] = Field(default_factory=list)


memory_llm = ChatOpenAI(model=MODEL_NAME, temperature=0)
memory_extractor = memory_llm.with_structured_output(MemoryDecision)

_STORE_STACK = ExitStack()
memory_store: BaseStore | None = None


def _setup_memory_store() -> BaseStore | None:
    if not POSTGRES_STORE_URI or PostgresStore is None:
        return None

    store = _STORE_STACK.enter_context(PostgresStore.from_conn_string(POSTGRES_STORE_URI))
    store.setup()
    atexit.register(_STORE_STACK.close)
    return store


memory_store = _setup_memory_store()


def resolve_user_id(user_id: str | None) -> str:
    return str(user_id or DEFAULT_USER_ID)


def _memory_namespace(user_id: str) -> tuple[str, str, str]:
    return ("user", resolve_user_id(user_id), "details")


def get_user_memories(user_id: str | None, *, store: BaseStore | None = None) -> list[str]:
    active_store = store or memory_store
    if active_store is None:
        return []

    items = active_store.search(_memory_namespace(resolve_user_id(user_id)))
    return [item.value.get("data", "").strip() for item in items if item.value.get("data")]


def remember_node(state, config: RunnableConfig, *, store: BaseStore | None = None):
    active_store = store or memory_store
    if active_store is None or not state.get("messages"):
        return {}

    user_id = resolve_user_id(config.get("configurable", {}).get("user_id"))
    memories = get_user_memories(user_id, store=active_store)
    latest_message = state["messages"][-1]
    latest_text = getattr(latest_message, "content", "")
    if not isinstance(latest_message, HumanMessage) or not str(latest_text).strip():
        return {}

    existing = "\n".join(memories) if memories else "(empty)"
    decision: MemoryDecision = memory_extractor.invoke(
        [
            SystemMessage(content=MEMORY_PROMPT.format(user_details_content=existing)),
            {"role": "user", "content": str(latest_text)},
        ]
    )

    if decision.should_write:
        namespace = _memory_namespace(user_id)
        for memory in decision.memories:
            if memory.is_new and memory.text.strip():
                active_store.put(namespace, str(uuid.uuid4()), {"data": memory.text.strip()})

    return {}
