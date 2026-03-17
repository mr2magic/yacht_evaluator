"""Chat router tests — TDD."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.chat.service import ChatService
from app.database import Base, get_db
from app.main import app
from app.models.collection import Collection
from app.models.document import Document
from app.routers.chat import get_chat_service


@pytest.fixture(scope="module")
def chat_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def chat_db(chat_engine):
    with Session(chat_engine) as session:
        yield session
        session.rollback()


@pytest.fixture
def seeded_db(chat_db: Session):
    col = Collection(name="Chat Test Collection")
    chat_db.add(col)
    chat_db.flush()
    doc = Document(
        collection_id=col.id,
        title="Test Doc",
        source_type="file",
        source_path="test.pdf",
        format="pdf",
        chunk_count=2,
    )
    chat_db.add(doc)
    chat_db.flush()
    return {"col": col, "doc": doc, "db": chat_db}


@pytest.fixture
def mock_chat_service():
    svc = MagicMock(spec=ChatService)
    svc.chat.return_value = {
        "text": "The Mainship 390 has good range for the Great Loop.",
        "citations": [
            {"doc_id": 1, "chunk_index": 0, "text": "300 gallon fuel tank", "score": 0.88},
        ],
    }
    svc.summarize.return_value = "This document covers yacht specifications."
    svc.extract.return_value = {"engine": "Cummins", "fuel_capacity": "300 gal"}
    return svc


@pytest.fixture
def client(seeded_db, mock_chat_service) -> TestClient:
    db = seeded_db["db"]
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_chat_service] = lambda: mock_chat_service
    yield TestClient(app)
    app.dependency_overrides.clear()


# ── Chat ──────────────────────────────────────────────────────────────────────


def test_chat_returns_200(client: TestClient) -> None:
    response = client.post("/chat", json={"message": "What is the fuel range?"})
    assert response.status_code == 200


def test_chat_response_structure(client: TestClient) -> None:
    response = client.post("/chat", json={"message": "What is the range?"})
    body = response.json()
    assert "text" in body
    assert "citations" in body


def test_chat_with_collection(client: TestClient, mock_chat_service: MagicMock, seeded_db) -> None:
    col_id = seeded_db["col"].id
    client.post("/chat", json={"message": "Range?", "collection_id": col_id})
    call = mock_chat_service.chat.call_args
    assert call.kwargs.get("collection_id") == col_id or call.args[1] == col_id


def test_chat_message_required(client: TestClient) -> None:
    response = client.post("/chat", json={"collection_id": 1})
    assert response.status_code == 422


def test_chat_history_persists(client: TestClient) -> None:
    # First message
    r1 = client.post("/chat", json={"message": "What engines does it have?"})
    conv_id = r1.json().get("conversation_id")
    assert conv_id is not None

    # Second message in same conversation
    r2 = client.post("/chat", json={"message": "What speed?", "conversation_id": conv_id})
    assert r2.status_code == 200


def test_get_chat_history(client: TestClient) -> None:
    r = client.post("/chat", json={"message": "Hello"})
    conv_id = r.json()["conversation_id"]
    history = client.get(f"/chat/{conv_id}/history")
    assert history.status_code == 200
    messages = history.json()
    assert isinstance(messages, list)
    assert any(m["role"] == "user" for m in messages)


# ── Summarize ─────────────────────────────────────────────────────────────────


def test_summarize_document(client: TestClient, seeded_db, mock_chat_service: MagicMock) -> None:
    doc_id = seeded_db["doc"].id
    response = client.post(f"/documents/{doc_id}/summarize")
    assert response.status_code == 200
    body = response.json()
    assert "summary" in body
    assert body["document_id"] == doc_id


def test_summarize_not_found(client: TestClient) -> None:
    response = client.post("/documents/99999/summarize")
    assert response.status_code == 404


# ── Extract ───────────────────────────────────────────────────────────────────


def test_extract_document(client: TestClient, seeded_db) -> None:
    doc_id = seeded_db["doc"].id
    response = client.post(
        f"/documents/{doc_id}/extract",
        json={"fields": ["engine", "fuel_capacity"]},
    )
    assert response.status_code == 200
    body = response.json()
    assert "extracted" in body
    assert body["document_id"] == doc_id


def test_extract_not_found(client: TestClient) -> None:
    response = client.post(
        "/documents/99999/extract",
        json={"fields": ["engine"]},
    )
    assert response.status_code == 404


def test_extract_fields_required(client: TestClient, seeded_db) -> None:
    doc_id = seeded_db["doc"].id
    response = client.post(f"/documents/{doc_id}/extract", json={})
    assert response.status_code == 422
