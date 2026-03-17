"""Ingest API router tests — use FastAPI dependency_overrides to mock service."""

import io
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.ingestion.service import IngestService
from app.main import app
from app.models.document import Document
from app.routers.ingest import get_ingest_service


def make_fake_doc(doc_id: int = 42, chunk_count: int = 5) -> MagicMock:
    doc = MagicMock(spec=Document)
    doc.id = doc_id
    doc.chunk_count = chunk_count
    return doc


@pytest.fixture
def client() -> TestClient:
    fake_doc = make_fake_doc()
    mock_svc = MagicMock(spec=IngestService)
    mock_svc.ingest_file.return_value = fake_doc
    mock_svc.ingest_url.return_value = fake_doc

    mock_db = MagicMock()

    app.dependency_overrides[get_ingest_service] = lambda: mock_svc
    app.dependency_overrides[get_db] = lambda: mock_db

    yield TestClient(app)

    app.dependency_overrides.clear()


def test_upload_file_returns_202(client: TestClient) -> None:
    response = client.post(
        "/ingest/file",
        data={"collection_id": "1"},
        files={"file": ("test.pdf", io.BytesIO(b"fake pdf bytes"), "application/pdf")},
    )
    assert response.status_code == 202
    body = response.json()
    assert body["doc_id"] == 42
    assert body["status"] == "complete"
    assert body["chunk_count"] == 5


def test_upload_file_missing_collection_returns_422(client: TestClient) -> None:
    response = client.post(
        "/ingest/file",
        files={"file": ("test.pdf", io.BytesIO(b"data"), "application/pdf")},
    )
    assert response.status_code == 422


def test_ingest_url_returns_202(client: TestClient) -> None:
    response = client.post(
        "/ingest/url",
        json={"url": "https://example.com/article", "collection_id": 1},
    )
    assert response.status_code == 202
    body = response.json()
    assert body["doc_id"] == 42
    assert body["status"] == "complete"


def test_ingest_url_missing_url_returns_422(client: TestClient) -> None:
    response = client.post("/ingest/url", json={"collection_id": 1})
    assert response.status_code == 422


def test_upload_file_service_raises_valueerror_returns_400(client: TestClient) -> None:
    import io

    from app.ingestion.service import IngestService

    mock_svc = MagicMock(spec=IngestService)
    mock_svc.ingest_file.side_effect = ValueError("Unsupported format")
    mock_db = MagicMock()
    app.dependency_overrides[get_ingest_service] = lambda: mock_svc
    app.dependency_overrides[get_db] = lambda: mock_db
    client2 = TestClient(app)

    response = client2.post(
        "/ingest/file",
        data={"collection_id": "1"},
        files={"file": ("test.xyz", io.BytesIO(b"data"), "application/octet-stream")},
    )
    app.dependency_overrides.clear()
    assert response.status_code == 400


def test_ingest_url_service_raises_exception_returns_400(client: TestClient) -> None:
    from app.ingestion.service import IngestService

    mock_svc = MagicMock(spec=IngestService)
    mock_svc.ingest_url.side_effect = Exception("Fetch failed")
    mock_db = MagicMock()
    app.dependency_overrides[get_ingest_service] = lambda: mock_svc
    app.dependency_overrides[get_db] = lambda: mock_db
    client2 = TestClient(app)

    response = client2.post(
        "/ingest/url",
        json={"url": "https://example.com/bad", "collection_id": 1},
    )
    app.dependency_overrides.clear()
    assert response.status_code == 400
