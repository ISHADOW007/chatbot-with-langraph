from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_core.tools import tool
from langchain_openai import OpenAIEmbeddings

from backend.config import EMBEDDING_MODEL
from backend.storage import (
    load_json_file,
    register_thread,
    thread_metadata_path,
    thread_pdf_path,
    write_json_file,
)

embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL)

_THREAD_RETRIEVERS: dict[str, Any] = {}
_THREAD_METADATA: dict[str, dict] = {}


def _build_retriever_from_pdf(pdf_path) -> tuple[Any, dict]:
    loader = PyPDFLoader(str(pdf_path))
    docs = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", " ", ""],
    )
    chunks = splitter.split_documents(docs)

    vector_store = FAISS.from_documents(chunks, embeddings)
    retriever = vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 4},
    )
    return retriever, {"documents": len(docs), "chunks": len(chunks)}


def _get_retriever(thread_id: str | None):
    if not thread_id:
        return None

    resolved_thread_id = str(thread_id)
    cached = _THREAD_RETRIEVERS.get(resolved_thread_id)
    if cached is not None:
        return cached

    pdf_path = thread_pdf_path(resolved_thread_id)
    if not pdf_path.exists():
        return None

    retriever, summary = _build_retriever_from_pdf(pdf_path)
    disk_metadata = load_json_file(thread_metadata_path(resolved_thread_id))
    metadata = {
        "filename": disk_metadata.get("filename", pdf_path.name),
        "documents": summary["documents"],
        "chunks": summary["chunks"],
        "uploaded_at": disk_metadata.get("uploaded_at"),
    }
    _THREAD_RETRIEVERS[resolved_thread_id] = retriever
    _THREAD_METADATA[resolved_thread_id] = metadata
    return retriever


def ingest_pdf(file_bytes: bytes, thread_id: str, filename: str | None = None) -> dict:
    if not file_bytes:
        raise ValueError("No bytes received for ingestion.")

    resolved_thread_id = register_thread(thread_id)
    pdf_path = thread_pdf_path(resolved_thread_id)
    pdf_path.write_bytes(file_bytes)

    retriever, summary = _build_retriever_from_pdf(pdf_path)
    metadata = {
        "filename": filename or pdf_path.name,
        "documents": summary["documents"],
        "chunks": summary["chunks"],
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
    }

    _THREAD_RETRIEVERS[resolved_thread_id] = retriever
    _THREAD_METADATA[resolved_thread_id] = metadata
    write_json_file(thread_metadata_path(resolved_thread_id), metadata)
    return metadata


def thread_has_document(thread_id: str) -> bool:
    return thread_pdf_path(str(thread_id)).exists()


def thread_document_metadata(thread_id: str) -> dict:
    resolved_thread_id = str(thread_id)
    cached = _THREAD_METADATA.get(resolved_thread_id)
    if cached:
        return cached

    disk_metadata = load_json_file(thread_metadata_path(resolved_thread_id))
    if disk_metadata:
        _THREAD_METADATA[resolved_thread_id] = disk_metadata
    return disk_metadata


@tool
def rag_tool(query: str, thread_id: str | None = None) -> dict:
    """Retrieve relevant chunks from the uploaded PDF for the current thread."""
    retriever = _get_retriever(thread_id)
    if retriever is None:
        return {
            "error": "No document indexed for this chat. Upload a PDF first.",
            "query": query,
        }

    result = retriever.invoke(query)
    return {
        "query": query,
        "context": [doc.page_content for doc in result],
        "metadata": [doc.metadata for doc in result],
        "source_file": thread_document_metadata(str(thread_id)).get("filename"),
    }
