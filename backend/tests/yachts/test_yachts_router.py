"""Yacht router tests — TDD."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.database import Base, get_db
from app.main import app


@pytest.fixture(scope="module")
def yacht_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def yacht_db(yacht_engine):
    with Session(yacht_engine) as session:
        yield session
        session.rollback()


@pytest.fixture
def client(yacht_db: Session) -> TestClient:
    app.dependency_overrides[get_db] = lambda: yacht_db
    yield TestClient(app)
    app.dependency_overrides.clear()


# ── Yacht CRUD ────────────────────────────────────────────────────────────────


def test_list_yachts_empty(client: TestClient) -> None:
    response = client.get("/yachts")
    assert response.status_code == 200
    assert response.json() == []


def test_create_yacht(client: TestClient) -> None:
    response = client.post(
        "/yachts",
        json={
            "name": "Mainship 390",
            "make": "Mainship",
            "model": "390",
            "year": 2003,
            "asking_price": 95000,
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Mainship 390"
    assert body["id"] is not None


def test_create_yacht_name_required(client: TestClient) -> None:
    response = client.post("/yachts", json={"make": "Mainship"})
    assert response.status_code == 422


def test_list_yachts_returns_created(client: TestClient) -> None:
    client.post("/yachts", json={"name": "Gemini 105Mc"})
    response = client.get("/yachts")
    assert response.status_code == 200
    names = [y["name"] for y in response.json()]
    assert "Gemini 105Mc" in names


def test_get_yacht(client: TestClient) -> None:
    r = client.post("/yachts", json={"name": "Nordic Tug 37"})
    yacht_id = r.json()["id"]
    response = client.get(f"/yachts/{yacht_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Nordic Tug 37"


def test_get_yacht_not_found(client: TestClient) -> None:
    response = client.get("/yachts/99999")
    assert response.status_code == 404


def test_update_yacht(client: TestClient) -> None:
    r = client.post("/yachts", json={"name": "Old Name"})
    yacht_id = r.json()["id"]
    response = client.put(f"/yachts/{yacht_id}", json={"name": "New Name", "year": 2005})
    assert response.status_code == 200
    assert response.json()["name"] == "New Name"
    assert response.json()["year"] == 2005


def test_update_yacht_not_found(client: TestClient) -> None:
    response = client.put("/yachts/99999", json={"name": "X"})
    assert response.status_code == 404


def test_delete_yacht(client: TestClient) -> None:
    r = client.post("/yachts", json={"name": "To Delete"})
    yacht_id = r.json()["id"]
    response = client.delete(f"/yachts/{yacht_id}")
    assert response.status_code == 204
    assert client.get(f"/yachts/{yacht_id}").status_code == 404


def test_delete_yacht_not_found(client: TestClient) -> None:
    response = client.delete("/yachts/99999")
    assert response.status_code == 404


# ── Document linking ──────────────────────────────────────────────────────────


def test_link_document_to_yacht(client: TestClient, yacht_db: Session) -> None:
    from app.models.collection import Collection
    from app.models.document import Document

    col = Collection(name="Test Col")
    yacht_db.add(col)
    yacht_db.flush()
    doc = Document(
        collection_id=col.id,
        title="Survey Report",
        source_type="file",
        source_path="survey.pdf",
        format="pdf",
        chunk_count=5,
    )
    yacht_db.add(doc)
    yacht_db.flush()

    r = client.post("/yachts", json={"name": "Survey Yacht"})
    yacht_id = r.json()["id"]

    response = client.post(f"/yachts/{yacht_id}/documents", json={"document_id": doc.id})
    assert response.status_code == 201


def test_link_document_yacht_not_found(client: TestClient) -> None:
    response = client.post("/yachts/99999/documents", json={"document_id": 1})
    assert response.status_code == 404


def test_list_yacht_documents(client: TestClient, yacht_db: Session) -> None:
    from app.models.collection import Collection
    from app.models.document import Document

    col = Collection(name="Doc List Col")
    yacht_db.add(col)
    yacht_db.flush()
    doc = Document(
        collection_id=col.id,
        title="Sea Trial Notes",
        source_type="file",
        source_path="notes.txt",
        format="txt",
        chunk_count=2,
    )
    yacht_db.add(doc)
    yacht_db.flush()

    r = client.post("/yachts", json={"name": "Sea Trial Yacht"})
    yacht_id = r.json()["id"]
    client.post(f"/yachts/{yacht_id}/documents", json={"document_id": doc.id})

    response = client.get(f"/yachts/{yacht_id}/documents")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Sea Trial Notes"
