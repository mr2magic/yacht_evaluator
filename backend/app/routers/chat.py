"""Chat, summarize, and extract endpoints."""

import uuid
from typing import Annotated, Any

import anthropic
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.chat.service import ChatService
from app.config import settings
from app.database import get_db
from app.ingestion.vector_store import VectorStore
from app.models.document import Document

router = APIRouter(tags=["chat"])

# In-memory conversation history: {conversation_id: [{"role": ..., "content": ...}]}
_history: dict[str, list[dict[str, str]]] = {}


def get_chat_service() -> ChatService:
    store = VectorStore(persist_path=settings.chroma_persist_path)
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return ChatService(vector_store=store, anthropic_client=client)


# ── Schemas ───────────────────────────────────────────────────────────────────


class ChatRequest(BaseModel):
    message: str
    collection_id: int | None = None
    conversation_id: str | None = None


class CitationOut(BaseModel):
    doc_id: int | None
    chunk_index: int
    text: str
    score: float


class ChatResponse(BaseModel):
    text: str
    citations: list[CitationOut]
    conversation_id: str


class HistoryMessage(BaseModel):
    role: str
    content: str


class SummarizeResponse(BaseModel):
    document_id: int
    summary: str


class ExtractRequest(BaseModel):
    fields: list[str]


class ExtractResponse(BaseModel):
    document_id: int
    extracted: dict[str, Any]


# ── Chat ──────────────────────────────────────────────────────────────────────


@router.post("/chat", response_model=ChatResponse)
def chat(
    body: ChatRequest,
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> ChatResponse:
    conv_id = body.conversation_id or str(uuid.uuid4())
    history = _history.setdefault(conv_id, [])

    history.append({"role": "user", "content": body.message})

    result = service.chat(messages=list(history), collection_id=body.collection_id)

    history.append({"role": "assistant", "content": result["text"]})

    return ChatResponse(
        text=result["text"],
        citations=[CitationOut(**c) for c in result["citations"]],
        conversation_id=conv_id,
    )


@router.get("/chat/{conversation_id}/history", response_model=list[HistoryMessage])
def get_history(conversation_id: str) -> list[HistoryMessage]:
    messages = _history.get(conversation_id, [])
    return [HistoryMessage(**m) for m in messages]


@router.delete("/chat/{conversation_id}", status_code=204)
def clear_conversation(conversation_id: str) -> None:
    _history.pop(conversation_id, None)


# ── Summarize ─────────────────────────────────────────────────────────────────


def _get_doc_text(doc: Document) -> str:
    """Return a placeholder text for source-referenced documents.
    In production this would retrieve reconstructed text from ChromaDB chunks."""
    return f"[Document: {doc.title} ({doc.source_path})]"


@router.post("/documents/{doc_id}/summarize", response_model=SummarizeResponse)
def summarize_document(
    doc_id: int,
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> SummarizeResponse:
    doc = db.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")

    text = _get_doc_text(doc)
    summary = service.summarize(text=text, title=doc.title)
    return SummarizeResponse(document_id=doc_id, summary=summary)


# ── Extract ───────────────────────────────────────────────────────────────────


@router.post("/documents/{doc_id}/extract", response_model=ExtractResponse)
def extract_document(
    doc_id: int,
    body: ExtractRequest,
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> ExtractResponse:
    doc = db.get(Document, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")

    text = _get_doc_text(doc)
    extracted = service.extract(text=text, fields=body.fields)
    return ExtractResponse(document_id=doc_id, extracted=extracted)
