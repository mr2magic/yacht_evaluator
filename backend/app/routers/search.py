from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.ingestion.vector_store import VectorStore
from app.models.document import Document

router = APIRouter(prefix="/search", tags=["search"])


def get_search_store() -> VectorStore:
    return VectorStore(persist_path=settings.chroma_persist_path)


# ── Schemas ───────────────────────────────────────────────────────────────────


class SearchRequest(BaseModel):
    query: str
    collection_id: int | None = None
    n_results: int = 10


class DocumentRef(BaseModel):
    id: int
    title: str
    format: str
    source_type: str
    source_path: str


class SearchResult(BaseModel):
    text: str
    score: float
    chunk_index: int
    document: DocumentRef


# ── Route ─────────────────────────────────────────────────────────────────────


@router.post("", response_model=list[SearchResult])
def search(
    body: SearchRequest,
    db: Annotated[Session, Depends(get_db)],
    store: Annotated[VectorStore, Depends(get_search_store)],
) -> list[SearchResult]:
    collection_ids = [body.collection_id] if body.collection_id is not None else None

    raw = store.query(
        text=body.query,
        collection_ids=collection_ids,
        n_results=body.n_results,
    )

    # Hydrate with document metadata from PostgreSQL
    doc_cache: dict[int, Document | None] = {}
    results: list[SearchResult] = []

    for item in raw:
        doc_id: int = item["metadata"].get("doc_id", 0)
        chunk_index: int = item["metadata"].get("chunk_index", 0)
        distance: float = item.get("distance", 1.0)
        score = max(0.0, 1.0 - distance)

        if doc_id not in doc_cache:
            doc_cache[doc_id] = db.get(Document, doc_id)

        doc = doc_cache[doc_id]
        if doc is None:
            continue

        results.append(
            SearchResult(
                text=item["text"],
                score=round(score, 4),
                chunk_index=chunk_index,
                document=DocumentRef(
                    id=doc.id,
                    title=doc.title,
                    format=doc.format,
                    source_type=doc.source_type,
                    source_path=doc.source_path,
                ),
            )
        )

    return sorted(results, key=lambda r: r.score, reverse=True)
