import os

from sqlalchemy.orm import Session

from app.ingestion.chunker import chunk_text
from app.ingestion.parsers.factory import get_parser
from app.ingestion.parsers.url import UrlParser
from app.ingestion.vector_store import VectorStore
from app.models.document import Document


def _ext(filename: str) -> str:
    return os.path.splitext(filename)[1].lstrip(".").lower() or "txt"


class IngestService:
    def __init__(self, vector_store: VectorStore) -> None:
        self.vector_store = vector_store

    def ingest_file(
        self,
        file_bytes: bytes,
        filename: str,
        collection_id: int,
        session: Session,
    ) -> Document:
        fmt = _ext(filename)
        parser = get_parser(fmt)
        if isinstance(parser, UrlParser):
            raise ValueError(f"Cannot use URL parser for file ingestion (format: {fmt!r})")
        result = parser.parse(file_bytes)

        chunks = chunk_text(result.text)
        metadatas = [
            {"doc_id": 0, "collection_id": collection_id, "chunk_index": i}
            for i in range(len(chunks))
        ]

        doc = Document(
            collection_id=collection_id,
            title=filename,
            source_type="file",
            source_path=filename,
            format=fmt,
            chunk_count=len(chunks),
        )
        session.add(doc)
        session.flush()

        # Update doc_id in metadatas now that we have the real id
        for m in metadatas:
            m["doc_id"] = doc.id

        self.vector_store.add_chunks(
            doc_id=doc.id,
            chunks=chunks,
            metadatas=metadatas,
        )

        return doc

    def ingest_url(
        self,
        url: str,
        collection_id: int,
        session: Session,
        title: str | None = None,
    ) -> Document:
        parser = UrlParser()
        result = parser.parse_url(url)

        chunks = chunk_text(result.text)
        doc_title = title or result.metadata.get("title") or url

        doc = Document(
            collection_id=collection_id,
            title=doc_title,
            source_type="url",
            source_path=url,
            format="html",
            chunk_count=len(chunks),
        )
        session.add(doc)
        session.flush()

        metadatas = [
            {"doc_id": doc.id, "collection_id": collection_id, "chunk_index": i}
            for i in range(len(chunks))
        ]

        self.vector_store.add_chunks(
            doc_id=doc.id,
            chunks=chunks,
            metadatas=metadatas,
        )

        return doc
