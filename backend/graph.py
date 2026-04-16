from __future__ import annotations

import sqlite3
from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from backend.config import DB_PATH, MODEL_NAME
from backend.memory import SYSTEM_PROMPT_TEMPLATE, get_user_memories, memory_store, remember_node, resolve_user_id
from backend.rag import thread_document_metadata
from backend.tools import tools

llm = ChatOpenAI(model=MODEL_NAME)
llm_with_tools = llm.bind_tools(tools)


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def chat_node(state: ChatState, config=None, *, store=None):
    thread_id = None
    user_id = resolve_user_id(None)
    if config and isinstance(config, dict):
        thread_id = config.get("configurable", {}).get("thread_id")
        user_id = resolve_user_id(config.get("configurable", {}).get("user_id"))

    doc_meta = thread_document_metadata(str(thread_id)) if thread_id else {}
    user_memories = get_user_memories(user_id, store=store or memory_store)
    doc_hint = (
        f"The current thread has a PDF named '{doc_meta.get('filename')}'. "
        if doc_meta
        else "No PDF is currently available for this thread. "
    )

    system_message = SystemMessage(
        content=(
            SYSTEM_PROMPT_TEMPLATE.format(
                user_details_content="\n".join(user_memories) or "(empty)"
            )
            + "\n\n"
            + doc_hint
            + "For questions about the uploaded PDF, call the `rag_tool` and include the "
            + f"thread_id `{thread_id}`. You can also use the web search, stock price, and "
            + "calculator tools when helpful. You can also use expense tracker tools to add "
            + "expenses, list expenses in a date range, summarize expenses, and inspect "
            + "available categories. If any tool returns an error, do not hide it: clearly "
            + "tell the user the exact tool error and the likely configuration issue."
        )
    )

    messages = [system_message, *state["messages"]]
    response = llm_with_tools.invoke(messages, config=config)
    return {"messages": [response]}


tool_node = ToolNode(tools)
conn = sqlite3.connect(database=str(DB_PATH), check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

graph = StateGraph(ChatState)
graph.add_node("remember", remember_node)
graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)
graph.add_edge(START, "remember")
graph.add_edge("remember", "chat_node")
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge("tools", "chat_node")

compile_kwargs = {"checkpointer": checkpointer}
if memory_store is not None:
    compile_kwargs["store"] = memory_store

chatbot = graph.compile(**compile_kwargs)
