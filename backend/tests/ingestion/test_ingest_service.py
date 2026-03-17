"""Ingest service tests — mocks parsers and vector store."""

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.database import Base
from app.ingestion.parsers.base import ParseResult
from app.ingestion.service import IngestService
from app.models.collection import Collection


@pytest.fixture(scope="module")
def svc_engine():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def svc_db(svc_engine):
    with Session(svc_engine) as session:
        yield session
        session.rollback()


@pytest.fixture
def mock_store():
    store = MagicMock()
    store.add_chunks = MagicMock()
    return store


@pytest.fixture
def service(mock_store) -> IngestService:
    return IngestService(vector_store=mock_store)


def test_ingest_file_creates_document(
    service: IngestService, svc_db: Session, mock_store: MagicMock
) -> None:
    col = Collection(name="Test Collection")
    svc_db.add(col)
    svc_db.flush()

    pdf_bytes = b"%PDF-1.4 fake pdf content for testing"
    fake_result = ParseResult(
        text="This yacht has twin diesel engines.",
        sections=[{"title": "Page 1", "text": "twin diesel engines"}],
    )

    with patch("app.ingestion.service.get_parser") as mock_get_parser:
        mock_parser = MagicMock()
        mock_parser.parse.return_value = fake_result
        mock_get_parser.return_value = mock_parser

        doc = service.ingest_file(
            file_bytes=pdf_bytes,
            filename="mainship390.pdf",
            collection_id=col.id,
            session=svc_db,
        )

    assert doc.id is not None
    assert doc.collection_id == col.id
    assert doc.format == "pdf"
    assert doc.chunk_count > 0
    mock_store.add_chunks.assert_called_once()


def test_ingest_file_detects_format(service: IngestService, svc_db: Session) -> None:
    col = Collection(name="Test Col 2")
    svc_db.add(col)
    svc_db.flush()

    fake_result = ParseResult(text="Some epub content here.")

    with patch("app.ingestion.service.get_parser") as mock_get_parser:
        mock_parser = MagicMock()
        mock_parser.parse.return_value = fake_result
        mock_get_parser.return_value = mock_parser

        doc = service.ingest_file(
            file_bytes=b"fake epub bytes",
            filename="book.epub",
            collection_id=col.id,
            session=svc_db,
        )

    assert doc.format == "epub"
    mock_get_parser.assert_called_with("epub")


def test_ingest_url_creates_document(
    service: IngestService, svc_db: Session, mock_store: MagicMock
) -> None:
    col = Collection(name="Web Col")
    svc_db.add(col)
    svc_db.flush()

    fake_result = ParseResult(
        text="Best trawlers for the Great Loop.",
        metadata={"url": "https://example.com/trawlers"},
    )

    with patch("app.ingestion.service.UrlParser") as MockUrlParser:
        mock_parser_instance = MagicMock()
        mock_parser_instance.parse_url.return_value = fake_result
        MockUrlParser.return_value = mock_parser_instance

        doc = service.ingest_url(
            url="https://example.com/trawlers",
            collection_id=col.id,
            session=svc_db,
        )

    assert doc.source_type == "url"
    assert doc.source_path == "https://example.com/trawlers"
    assert doc.format == "html"
    mock_store.add_chunks.assert_called()


def test_ingest_assigns_collection_metadata(service: IngestService, svc_db: Session) -> None:
    col = Collection(name="Meta Col")
    svc_db.add(col)
    svc_db.flush()

    fake_result = ParseResult(text="Content with metadata.")

    with patch("app.ingestion.service.get_parser") as mock_get_parser:
        mock_parser = MagicMock()
        mock_parser.parse.return_value = fake_result
        mock_get_parser.return_value = mock_parser

        service.ingest_file(
            file_bytes=b"content",
            filename="doc.txt",
            collection_id=col.id,
            session=svc_db,
        )

    # vector store should be called with collection_id in metadata
    call_kwargs = service.vector_store.add_chunks.call_args
    metadatas = call_kwargs[1]["metadatas"] if call_kwargs[1] else call_kwargs[0][2]
    assert all(m.get("collection_id") == col.id for m in metadatas)
