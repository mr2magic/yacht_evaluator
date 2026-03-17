from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from pydantic import BaseModel, HttpUrl
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.ingestion.service import IngestService
from app.ingestion.vector_store import VectorStore

router = APIRouter(prefix="/ingest", tags=["ingest"])


def get_ingest_service() -> IngestService:
    store = VectorStore(persist_path=settings.chroma_persist_path)
    return IngestService(vector_store=store)


class IngestResponse(BaseModel):
    doc_id: int
    status: str
    chunk_count: int


class UrlIngestRequest(BaseModel):
    url: HttpUrl
    collection_id: int
    title: str | None = None


@router.post("/file", status_code=202, response_model=IngestResponse)
async def ingest_file(
    file: UploadFile,
    collection_id: Annotated[int, Form()],
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[IngestService, Depends(get_ingest_service)],
) -> IngestResponse:
    data = await file.read()
    filename = file.filename or "upload"
    try:
        doc = service.ingest_file(
            file_bytes=data,
            filename=filename,
            collection_id=collection_id,
            session=db,
        )
        db.commit()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return IngestResponse(doc_id=doc.id, status="complete", chunk_count=doc.chunk_count)


@router.post("/url", status_code=202, response_model=IngestResponse)
def ingest_url(
    body: UrlIngestRequest,
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[IngestService, Depends(get_ingest_service)],
) -> IngestResponse:
    try:
        doc = service.ingest_url(
            url=str(body.url),
            collection_id=body.collection_id,
            session=db,
            title=body.title,
        )
        db.commit()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return IngestResponse(doc_id=doc.id, status="complete", chunk_count=doc.chunk_count)
