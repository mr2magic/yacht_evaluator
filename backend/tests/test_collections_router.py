"""Collections API router tests — TDD."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.database import Base, get_db
from app.main import app


@pytest.fixture(scope="module")
def col_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def col_db(col_engine):
    with Session(col_engine) as session:
        yield session
        session.rollback()


@pytest.fixture
def client(col_db: Session) -> TestClient:
    app.dependency_overrides[get_db] = lambda: col_db
    yield TestClient(app)
    app.dependency_overrides.clear()


# ── Create ────────────────────────────────────────────────────────────────────


def test_create_collection(client: TestClient) -> None:
    response = client.post(
        "/collections",
        json={"name": "Reference Docs", "description": "General reference"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Reference Docs"
    assert body["description"] == "General reference"
    assert "id" in body
    assert "created_at" in body


def test_create_collection_name_required(client: TestClient) -> None:
    response = client.post("/collections", json={"description": "No name"})
    assert response.status_code == 422


def test_create_collection_minimal(client: TestClient) -> None:
    response = client.post("/collections", json={"name": "Minimal"})
    assert response.status_code == 201
    assert response.json()["description"] is None


# ── List ──────────────────────────────────────────────────────────────────────


def test_list_collections(client: TestClient) -> None:
    client.post("/collections", json={"name": "Col A"})
    client.post("/collections", json={"name": "Col B"})
    response = client.get("/collections")
    assert response.status_code == 200
    names = [c["name"] for c in response.json()]
    assert "Col A" in names
    assert "Col B" in names


def test_list_collections_empty(client: TestClient) -> None:
    response = client.get("/collections")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


# ── Get single ────────────────────────────────────────────────────────────────


def test_get_collection(client: TestClient) -> None:
    create = client.post("/collections", json={"name": "Get Me"})
    col_id = create.json()["id"]
    response = client.get(f"/collections/{col_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Get Me"


def test_get_collection_not_found(client: TestClient) -> None:
    response = client.get("/collections/99999")
    assert response.status_code == 404


# ── Update ────────────────────────────────────────────────────────────────────


def test_rename_collection(client: TestClient) -> None:
    create = client.post("/collections", json={"name": "Old Name"})
    col_id = create.json()["id"]
    response = client.put(f"/collections/{col_id}", json={"name": "New Name"})
    assert response.status_code == 200
    assert response.json()["name"] == "New Name"


def test_update_collection_description(client: TestClient) -> None:
    create = client.post("/collections", json={"name": "Desc Test"})
    col_id = create.json()["id"]
    response = client.put(
        f"/collections/{col_id}",
        json={"name": "Desc Test", "description": "Updated description"},
    )
    assert response.status_code == 200
    assert response.json()["description"] == "Updated description"


def test_update_collection_not_found(client: TestClient) -> None:
    response = client.put("/collections/99999", json={"name": "X"})
    assert response.status_code == 404


# ── Delete ────────────────────────────────────────────────────────────────────


def test_delete_collection(client: TestClient) -> None:
    create = client.post("/collections", json={"name": "To Delete"})
    col_id = create.json()["id"]
    response = client.delete(f"/collections/{col_id}")
    assert response.status_code == 204
    assert client.get(f"/collections/{col_id}").status_code == 404


def test_delete_collection_not_found(client: TestClient) -> None:
    response = client.delete("/collections/99999")
    assert response.status_code == 404


# ── Documents ─────────────────────────────────────────────────────────────────


def test_list_documents_in_collection(client: TestClient) -> None:
    create = client.post("/collections", json={"name": "Doc Col"})
    col_id = create.json()["id"]
    response = client.get(f"/collections/{col_id}/documents")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_list_documents_collection_not_found(client: TestClient) -> None:
    response = client.get("/collections/99999/documents")
    assert response.status_code == 404


def test_remove_document_from_collection(client: TestClient, col_db: Session) -> None:
    from app.models.collection import Collection
    from app.models.document import Document

    col = Collection(name="Remove Doc Col")
    col_db.add(col)
    col_db.flush()

    doc = Document(
        collection_id=col.id,
        title="Test Doc",
        source_type="file",
        source_path="test.pdf",
        format="pdf",
    )
    col_db.add(doc)
    col_db.flush()

    response = client.delete(f"/collections/{col.id}/documents/{doc.id}")
    assert response.status_code == 204
