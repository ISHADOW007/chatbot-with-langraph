from __future__ import annotations

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.chat_service import chat_with_thread, get_thread_detail, get_user_memory_profile, list_threads
from backend.config import CORS_ORIGINS
from backend.rag import ingest_pdf
from backend.storage import register_thread
from backend.tools import expense_categories


class ChatRequest(BaseModel):
    message: str
    user_id: str | None = None


app = FastAPI(title="LangGraph PDF Chatbot API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.get("/api/threads")
def get_threads() -> dict:
    return {"threads": list_threads()}


@app.post("/api/threads")
def create_thread() -> dict:
    thread_id = register_thread()
    return get_thread_detail(thread_id)


@app.get("/api/threads/{thread_id}")
def get_thread(thread_id: str) -> dict:
    return get_thread_detail(thread_id)


@app.post("/api/threads/{thread_id}/messages")
def post_message(thread_id: str, payload: ChatRequest) -> dict:
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    return chat_with_thread(thread_id, payload.message.strip(), payload.user_id)


@app.get("/api/users/{user_id}/memories")
def get_user_memories(user_id: str) -> dict:
    return get_user_memory_profile(user_id)


@app.get("/api/debug/expense-categories")
def debug_expense_categories() -> dict:
    return expense_categories.invoke({})


@app.post("/api/threads/{thread_id}/documents")
async def upload_document(thread_id: str, file: UploadFile = File(...)) -> dict:
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    file_bytes = await file.read()
    try:
        summary = ingest_pdf(file_bytes, thread_id=thread_id, filename=file.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=500, detail=f"Failed to ingest PDF: {exc}") from exc

    return {
        "thread_id": thread_id,
        "document": summary,
    }
