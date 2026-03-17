"""Search API router tests — TDD."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.database import Base, get_db
from app.ingestion.vector_store import VectorStore
from app.main import app
from app.models.collection import Collection
from app.models.document import Document
from app.routers.search import get_search_store


@pytest.fixture(scope="module")
def search_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def search_db(search_engine):
    with Session(search_engine) as session:
        yield session
        session.rollback()


@pytest.fixture
def seeded_db(search_db: Session):
    """Pre-populate DB with a collection and two documents."""
    col = Collection(name="Test Collection")
    search_db.add(col)
    search_db.flush()

    doc1 = Document(
        collection_id=col.id,
        title="Mainship 390 Brochure",
        source_type="file",
        source_path="mainship.pdf",
        format="pdf",
        chunk_count=3,
    )
    doc2 = Document(
        collection_id=col.id,
        title="Trawler Forum Thread",
        source_type="url",
        source_path="https://example.com/trawlers",
        format="html",
        chunk_count=2,
    )
    search_db.add_all([doc1, doc2])
    search_db.flush()
    return {"col": col, "doc1": doc1, "doc2": doc2, "db": search_db}


@pytest.fixture
def mock_store(seeded_db):
    """Mock VectorStore returning pre-built results referencing seeded docs."""
    doc1_id = seeded_db["doc1"].id
    doc2_id = seeded_db["doc2"].id
    store = MagicMock(spec=VectorStore)
    store.query.return_value = [
        {
            "text": "The Mainship 390 has twin diesel engines.",
            "metadata": {"doc_id": doc1_id, "collection_id": seeded_db["col"].id, "chunk_index": 0},
            "distance": 0.12,
        },
        {
            "text": "Best trawlers for the Great Loop include the Mainship.",
            "metadata": {"doc_id": doc2_id, "collection_id": seeded_db["col"].id, "chunk_index": 1},
            "distance": 0.31,
        },
    ]
    return store


@pytest.fixture
def client(seeded_db, mock_store) -> TestClient:
    db = seeded_db["db"]
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_search_store] = lambda: mock_store
    yield TestClient(app)
    app.dependency_overrides.clear()


# ── Search ────────────────────────────────────────────────────────────────────


def test_search_returns_results(client: TestClient) -> None:
    response = client.post("/search", json={"query": "diesel engines"})
    assert response.status_code == 200
    results = response.json()
    assert isinstance(results, list)
    assert len(results) == 2


def test_search_result_structure(client: TestClient) -> None:
    response = client.post("/search", json={"query": "trawler"})
    assert response.status_code == 200
    result = response.json()[0]
    assert "text" in result
    assert "score" in result
    assert "chunk_index" in result
    assert "document" in result
    doc = result["document"]
    assert "id" in doc
    assert "title" in doc
    assert "format" in doc
    assert "source_type" in doc


def test_search_results_sorted_by_score(client: TestClient) -> None:
    response = client.post("/search", json={"query": "mainship"})
    results = response.json()
    scores = [r["score"] for r in results]
    assert scores == sorted(scores, reverse=True)


def test_search_hydrates_document_title(client: TestClient, seeded_db) -> None:
    response = client.post("/search", json={"query": "diesel"})
    titles = [r["document"]["title"] for r in response.json()]
    assert "Mainship 390 Brochure" in titles


def test_search_with_collection_filter(
    client: TestClient, mock_store: MagicMock, seeded_db
) -> None:
    col_id = seeded_db["col"].id
    client.post("/search", json={"query": "trawler", "collection_id": col_id})
    mock_store.query.assert_called_with(
        text="trawler",
        collection_ids=[col_id],
        n_results=10,
    )


def test_search_without_filter_passes_none(client: TestClient, mock_store: MagicMock) -> None:
    client.post("/search", json={"query": "diesel"})
    mock_store.query.assert_called_with(
        text="diesel",
        collection_ids=None,
        n_results=10,
    )


def test_search_custom_n_results(client: TestClient, mock_store: MagicMock) -> None:
    client.post("/search", json={"query": "anchor", "n_results": 5})
    call = mock_store.query.call_args
    assert call.kwargs["n_results"] == 5


def test_search_query_required(client: TestClient) -> None:
    response = client.post("/search", json={"collection_id": 1})
    assert response.status_code == 422


def test_search_empty_results(client: TestClient, mock_store: MagicMock) -> None:
    mock_store.query.return_value = []
    response = client.post("/search", json={"query": "xyzzy"})
    assert response.status_code == 200
    assert response.json() == []
