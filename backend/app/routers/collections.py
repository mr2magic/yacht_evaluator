from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.ingestion.vector_store import VectorStore
from app.models.collection import Collection
from app.models.document import Document
from app.models.yacht import YachtDocument


def _get_vector_store() -> VectorStore:
    return VectorStore(persist_path=settings.chroma_persist_path)


router = APIRouter(prefix="/collections", tags=["collections"])


# ── Schemas ───────────────────────────────────────────────────────────────────


class CollectionCreate(BaseModel):
    name: str
    description: str | None = None


class CollectionUpdate(BaseModel):
    name: str
    description: str | None = None


class CollectionResponse(BaseModel):
    id: int
    name: str
    description: str | None
    created_at: datetime
    document_count: int = 0

    model_config = {"from_attributes": True}


class DocumentResponse(BaseModel):
    id: int
    title: str
    format: str
    source_type: str
    source_path: str
    chunk_count: int
    ingested_at: datetime

    model_config = {"from_attributes": True}


# ── Helpers ───────────────────────────────────────────────────────────────────


def _get_or_404(db: Session, col_id: int) -> Collection:
    col = db.get(Collection, col_id)
    if col is None:
        raise HTTPException(status_code=404, detail="Collection not found")
    return col


def _to_response(col: Collection, db: Session) -> CollectionResponse:
    count = db.query(Document).filter(Document.collection_id == col.id).count()
    return CollectionResponse(
        id=col.id,
        name=col.name,
        description=col.description,
        created_at=col.created_at,
        document_count=count,
    )


# ── Routes ────────────────────────────────────────────────────────────────────


@router.post("", status_code=201, response_model=CollectionResponse)
def create_collection(
    body: CollectionCreate,
    db: Annotated[Session, Depends(get_db)],
) -> CollectionResponse:
    col = Collection(name=body.name, description=body.description)
    db.add(col)
    db.commit()
    db.refresh(col)
    return _to_response(col, db)


@router.get("", response_model=list[CollectionResponse])
def list_collections(
    db: Annotated[Session, Depends(get_db)],
) -> list[CollectionResponse]:
    cols = db.query(Collection).order_by(Collection.created_at).all()
    return [_to_response(c, db) for c in cols]


@router.get("/{col_id}", response_model=CollectionResponse)
def get_collection(
    col_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> CollectionResponse:
    col = _get_or_404(db, col_id)
    return _to_response(col, db)


@router.put("/{col_id}", response_model=CollectionResponse)
def update_collection(
    col_id: int,
    body: CollectionUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> CollectionResponse:
    col = _get_or_404(db, col_id)
    col.name = body.name
    col.description = body.description
    db.commit()
    db.refresh(col)
    return _to_response(col, db)


@router.delete("/{col_id}", status_code=204)
def delete_collection(
    col_id: int,
    db: Annotated[Session, Depends(get_db)],
    vs: Annotated[VectorStore, Depends(_get_vector_store)],
) -> None:
    col = _get_or_404(db, col_id)
    docs = db.query(Document).filter(Document.collection_id == col_id).all()
    doc_ids = [d.id for d in docs]
    if doc_ids:
        db.query(YachtDocument).filter(YachtDocument.document_id.in_(doc_ids)).delete(
            synchronize_session="fetch"
        )
        for did in doc_ids:
            vs.delete_document(did)
    db.query(Document).filter(Document.collection_id == col_id).delete()
    db.delete(col)
    db.commit()


@router.get("/{col_id}/documents", response_model=list[DocumentResponse])
def list_documents(
    col_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> list[DocumentResponse]:
    _get_or_404(db, col_id)
    docs = (
        db.query(Document)
        .filter(Document.collection_id == col_id)
        .order_by(Document.ingested_at.desc())
        .all()
    )
    return [DocumentResponse.model_validate(d) for d in docs]


@router.delete("/{col_id}/documents/{doc_id}", status_code=204)
def remove_document(
    col_id: int,
    doc_id: int,
    db: Annotated[Session, Depends(get_db)],
    vs: Annotated[VectorStore, Depends(_get_vector_store)],
) -> None:
    _get_or_404(db, col_id)
    doc = db.query(Document).filter(Document.id == doc_id, Document.collection_id == col_id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found in collection")
    db.query(YachtDocument).filter(YachtDocument.document_id == doc_id).delete()
    vs.delete_document(doc_id)
    db.delete(doc)
    db.commit()
