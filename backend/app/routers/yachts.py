"""Yacht and yacht-document CRUD endpoints."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.checklist_response import ChecklistResponse
from app.models.document import Document
from app.models.evaluation import Evaluation
from app.models.yacht import Yacht, YachtDocument

router = APIRouter(prefix="/yachts", tags=["yachts"])


# ── Schemas ───────────────────────────────────────────────────────────────────


class YachtIn(BaseModel):
    name: str
    make: str | None = None
    model: str | None = None
    year: int | None = None
    asking_price: float | None = None
    location: str | None = None
    notes: str | None = None


class YachtOut(BaseModel):
    id: int
    name: str
    make: str | None
    model: str | None
    year: int | None
    asking_price: float | None
    location: str | None
    notes: str | None
    created_at: str

    @classmethod
    def from_orm(cls, y: Yacht) -> "YachtOut":
        return cls(
            id=y.id,
            name=y.name,
            make=y.make,
            model=y.model,
            year=y.year,
            asking_price=y.asking_price,
            location=y.location,
            notes=y.notes,
            created_at=y.created_at.isoformat(),
        )


class LinkDocumentIn(BaseModel):
    document_id: int


class DocumentOut(BaseModel):
    id: int
    title: str
    format: str
    source_type: str
    source_path: str
    chunk_count: int
    ingested_at: str

    @classmethod
    def from_orm(cls, d: Document) -> "DocumentOut":
        return cls(
            id=d.id,
            title=d.title,
            format=d.format,
            source_type=d.source_type,
            source_path=d.source_path,
            chunk_count=d.chunk_count,
            ingested_at=d.ingested_at.isoformat(),
        )


# ── Yacht CRUD ────────────────────────────────────────────────────────────────


@router.get("", response_model=list[YachtOut])
def list_yachts(db: Annotated[Session, Depends(get_db)]) -> list[YachtOut]:
    yachts = db.query(Yacht).order_by(Yacht.created_at.desc()).all()
    return [YachtOut.from_orm(y) for y in yachts]


@router.post("", response_model=YachtOut, status_code=201)
def create_yacht(body: YachtIn, db: Annotated[Session, Depends(get_db)]) -> YachtOut:
    yacht = Yacht(**body.model_dump())
    db.add(yacht)
    db.commit()
    db.refresh(yacht)
    return YachtOut.from_orm(yacht)


@router.get("/{yacht_id}", response_model=YachtOut)
def get_yacht(yacht_id: int, db: Annotated[Session, Depends(get_db)]) -> YachtOut:
    yacht = db.get(Yacht, yacht_id)
    if yacht is None:
        raise HTTPException(status_code=404, detail="Yacht not found")
    return YachtOut.from_orm(yacht)


@router.put("/{yacht_id}", response_model=YachtOut)
def update_yacht(yacht_id: int, body: YachtIn, db: Annotated[Session, Depends(get_db)]) -> YachtOut:
    yacht = db.get(Yacht, yacht_id)
    if yacht is None:
        raise HTTPException(status_code=404, detail="Yacht not found")
    for field, value in body.model_dump().items():
        setattr(yacht, field, value)
    db.commit()
    db.refresh(yacht)
    return YachtOut.from_orm(yacht)


@router.delete("/{yacht_id}", status_code=204)
def delete_yacht(yacht_id: int, db: Annotated[Session, Depends(get_db)]) -> None:
    yacht = db.get(Yacht, yacht_id)
    if yacht is None:
        raise HTTPException(status_code=404, detail="Yacht not found")
    db.query(ChecklistResponse).filter(ChecklistResponse.yacht_id == yacht_id).delete()
    db.query(YachtDocument).filter(YachtDocument.yacht_id == yacht_id).delete()
    db.query(Evaluation).filter(Evaluation.yacht_id == yacht_id).delete()
    db.delete(yacht)
    db.commit()


# ── Document linking ──────────────────────────────────────────────────────────


@router.post("/{yacht_id}/documents", status_code=201)
def link_document(
    yacht_id: int,
    body: LinkDocumentIn,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    if db.get(Yacht, yacht_id) is None:
        raise HTTPException(status_code=404, detail="Yacht not found")
    link = YachtDocument(yacht_id=yacht_id, document_id=body.document_id)
    db.add(link)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Document already linked to this yacht") from None
    return {"yacht_id": yacht_id, "document_id": body.document_id}


@router.get("/{yacht_id}/documents", response_model=list[DocumentOut])
def list_yacht_documents(
    yacht_id: int, db: Annotated[Session, Depends(get_db)]
) -> list[DocumentOut]:
    if db.get(Yacht, yacht_id) is None:
        raise HTTPException(status_code=404, detail="Yacht not found")
    links = db.query(YachtDocument).filter(YachtDocument.yacht_id == yacht_id).all()
    doc_ids = [lnk.document_id for lnk in links]
    docs = db.query(Document).filter(Document.id.in_(doc_ids)).all()
    return [DocumentOut.from_orm(d) for d in docs]
